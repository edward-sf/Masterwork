"""Shared by the held-back tests for flow-keep-ticks.

The tests run the command itself, `flow milestone-start`, in real repositories in a temporary
folder. They never call the function behind it: a build is free to change that function. Git is
not faked. Only GitHub is: the two functions the starting commit routes every `gh` call through,
and the project board.
"""
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
from flow import board, cli, gh

PLAN = """\
### M9.T1 First task

**Depends on:** none

**Goal:** %s

**Acceptance criteria**
- [ ] Criterion one
- [ ] Criterion two

---

### M9.T2 Second task

**Depends on:** M9.T1

**Goal:** %s

**Acceptance criteria**
- [ ] Only criterion
"""
GOALS = ("Do the first thing.", "Do the second thing.")
TEMPLATE = ".github/PULL_REQUEST_TEMPLATE/milestone.md"
NUMBERS = {"M9.T1": 21, "M9.T2": 22}


def git(cwd: Path, *args: str) -> str:
    command = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
               "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args]
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout


class FakeGh:
    """GitHub as milestone-start sees it: the issues that exist, and what the command sends."""

    def __init__(self, existing: list[dict[str, Any]]) -> None:
        self.existing = existing
        self.created: dict[str, str] = {}
        self.edited: dict[int, str] = {}

    @staticmethod
    def _body(args: list[str], input: str | None) -> str:
        if input is not None:
            return input
        return args[args.index("--body") + 1] if "--body" in args else ""

    def run(self, args: list[str], *, input: str | None = None, allow: tuple[int, ...] = (0,)) -> str:
        if args[:2] == ["issue", "create"]:
            self.created[args[args.index("--title") + 1]] = self._body(args, input)
            return "https://github.com/example/example/issues/77\n"
        if args[:2] == ["issue", "edit"]:
            self.edited[int(args[2])] = self._body(args, input)
        return ""

    def json(self, args: list[str], *, allow: tuple[int, ...] = (0,)) -> Any:
        if args[0] == "api" and "compare" in args[1]:
            return {"ahead_by": 3}
        if args[0] == "api":
            return [{"number": 5, "title": "M9 - Test milestone"}]
        if args[:2] == ["issue", "list"]:
            return self.existing
        if args[:2] == ["issue", "view"]:
            return next(i for i in self.existing if str(i["number"]) == args[2])
        if args[:2] == ["project", "item-list"]:
            return {"items": [{"content": {"number": int(i["number"])}, "status": "Ready"}
                              for i in self.existing]}
        if args[:2] == ["pr", "list"]:
            return [{"number": 10, "body": ""}]
        raise AssertionError(args)


def _start(monkeypatch: pytest.MonkeyPatch, existing: list[dict[str, Any]]) -> FakeGh:
    fake = FakeGh(existing)
    monkeypatch.setattr(gh, "run", fake.run)
    monkeypatch.setattr(gh, "json", fake.json)
    monkeypatch.setattr(board, "set_status", lambda n, s: True)
    assert cli.main(["milestone-start", "9"]) == 0
    return fake


@pytest.fixture
def issues(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """The two issues exactly as the command first made them, #21 and #22, nothing ticked.

    The working folder is left as a clone whose origin has the plan on its milestone branch, so a
    test can change an issue and run the command again with `restart`.
    """
    template = (Path.cwd().parents[1] / TEMPLATE).read_text()
    origin, seed, clone = tmp_path / "origin.git", tmp_path / "seed", tmp_path / "clone"
    git(tmp_path, "init", "--bare", str(origin))
    git(tmp_path, "init", str(seed))
    (seed / "docs" / "plans").mkdir(parents=True)
    (seed / "docs" / "plans" / "2026-m9-x.md").write_text(PLAN % GOALS)
    (seed / TEMPLATE).parent.mkdir(parents=True)
    (seed / TEMPLATE).write_text(template)
    git(seed, "add", "-A")
    git(seed, "commit", "-m", "the plan")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "origin", "HEAD:refs/heads/main", "HEAD:refs/heads/milestone/m9")
    git(tmp_path, "clone", "--branch", "main", str(origin), str(clone))
    monkeypatch.chdir(clone)
    made = _start(monkeypatch, []).created
    assert len(made) == 2, made
    return [{"number": NUMBERS[title.split()[0]], "title": title, "body": body,
             "labels": [{"name": "type:feature"}]} for title, body in made.items()]


def edit(existing: list[dict[str, Any]], number: int, old: str, new: str) -> None:
    """Change an issue's body as someone would on GitHub."""
    issue = next(i for i in existing if i["number"] == number)
    assert old in issue["body"], f"{old!r} is not in issue #{number}"
    issue["body"] = issue["body"].replace(old, new)


def restart(monkeypatch: pytest.MonkeyPatch, existing: list[dict[str, Any]]) -> FakeGh:
    """Run milestone-start again over `existing` issues. Returns what it sent to GitHub."""
    return _start(monkeypatch, existing)


def body_after(fake: FakeGh, existing: list[dict[str, Any]], number: int) -> str:
    """The issue's body once the command has run: what it sent, or what was there if it sent nothing."""
    if number in fake.edited:
        return fake.edited[number].replace("\r\n", "\n")
    return next(str(i["body"]) for i in existing if i["number"] == number).replace("\r\n", "\n")


def ticked(body: str, criterion: str) -> bool:
    """Whether the box for `criterion` is ticked. Fails if the body has no such box."""
    found = re.search(r"^\s*[-*] \[([ xX])\] %s\s*$" % re.escape(criterion), body, re.MULTILINE)
    assert found, f"no box for {criterion!r} in:\n{body}"
    return found.group(1) != " "
