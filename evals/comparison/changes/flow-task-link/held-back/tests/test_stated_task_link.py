"""Held-back acceptance tests: issue-pr links to the task as origin's milestone branch has it.

The repositories are real ones in a temporary folder, so git is not faked. Only GitHub is: the two
functions the starting commit routes every `gh` call through, and the project board.
"""
import subprocess
from pathlib import Path
from typing import Any

import pytest
from flow import board, cli, gh

PLAN = "docs/plans/2026-m0-x.md"
TEMPLATE = ".github/PULL_REQUEST_TEMPLATE/issue.md"
ON_ORIGIN = "M0.T2 thing on base"


def git(cwd: Path, *args: str) -> str:
    command = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args]
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout


def write_plan(repo: Path, heading: str, path: str = PLAN) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(f"### {heading}\n\n**Goal:** Do the thing.\n")


class FakeGh:
    def __init__(self) -> None:
        self.bodies: list[str] = []

    def run(self, args: list[str], *, input: str | None = None, allow: tuple[int, ...] = (0,)) -> str:
        if args[:2] == ["pr", "create"]:
            self.bodies.append(input or "")
            return "https://github.com/x/y/pull/99\n"
        return ""

    def json(self, args: list[str], *, allow: tuple[int, ...] = (0,)) -> Any:
        if args[:2] == ["issue", "view"]:
            return {"number": 2, "title": "M0.T2 thing", "labels": [], "url": "", "state": "OPEN"}
        raise AssertionError(args)


@pytest.fixture
def repos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, FakeGh]:
    """(seed, clone, GitHub). The clone is on an issue branch cut from origin's milestone branch."""
    template = (Path.cwd().parents[1] / TEMPLATE).read_text()
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    git(tmp_path, "init", "--bare", str(origin))
    git(tmp_path, "init", str(seed))
    write_plan(seed, ON_ORIGIN)
    (seed / TEMPLATE).parent.mkdir(parents=True)
    (seed / TEMPLATE).write_text(template)
    git(seed, "add", "-A")
    git(seed, "commit", "-m", "the plan")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/milestone/m0")
    git(tmp_path, "clone", "--branch", "main", str(origin), str(clone))
    git(clone, "switch", "--no-track", "-c", "2-thing", "origin/milestone/m0")
    fake = FakeGh()
    monkeypatch.setattr(gh, "run", fake.run)
    monkeypatch.setattr(gh, "json", fake.json)
    monkeypatch.setattr(board, "set_status", lambda n, s: True)
    monkeypatch.chdir(clone)
    return seed, clone, fake


def link_in(fake: FakeGh) -> str:
    assert cli.main(["issue-pr", "2", "fix: thing"]) == 0
    (body,) = fake.bodies
    return body


def expected(heading: str = ON_ORIGIN, path: str = PLAN) -> str:
    return f"/blob/milestone/m0/{path}#{cli.heading_anchor(heading)}"


def test_an_untouched_plan_links_to_its_task(repos: tuple[Path, Path, FakeGh]) -> None:
    assert expected() in link_in(repos[2])


def test_a_local_edit_to_the_plan_does_not_change_the_link(repos: tuple[Path, Path, FakeGh]) -> None:
    _, clone, fake = repos
    write_plan(clone, "M0.T2 thing, edited locally")
    body = link_in(fake)
    assert expected() in body
    assert cli.heading_anchor("M0.T2 thing, edited locally") not in body


def test_a_plan_renamed_locally_does_not_change_the_link(repos: tuple[Path, Path, FakeGh]) -> None:
    _, clone, fake = repos
    (clone / PLAN).rename(clone / "docs/plans/2026-m0-renamed.md")
    body = link_in(fake)
    assert expected() in body and "2026-m0-renamed.md" not in body


def test_a_plan_missing_locally_still_gets_its_link(repos: tuple[Path, Path, FakeGh]) -> None:
    _, clone, fake = repos
    (clone / PLAN).unlink()
    assert expected() in link_in(fake)


def test_the_link_follows_what_was_pushed_to_origin_since(repos: tuple[Path, Path, FakeGh]) -> None:
    seed, _, fake = repos
    write_plan(seed, "M0.T2 thing as updated on origin")
    git(seed, "commit", "-am", "reword the task")
    git(seed, "push", "origin", "HEAD:refs/heads/milestone/m0")
    assert expected("M0.T2 thing as updated on origin") in link_in(fake)
