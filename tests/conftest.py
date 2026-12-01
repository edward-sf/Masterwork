from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def git(root: Path, *args: str) -> str:
    """Run any git command, for test setup and assertions; the plugin itself only reads git."""
    return subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True, text=True).stdout


def git_state(root: Path):
    """HEAD, every ref and the staged paths: what Masterwork must leave as it found it."""
    return (git(root, "rev-parse", "HEAD"), git(root, "symbolic-ref", "HEAD"),
            git(root, "for-each-ref", "--format=%(refname) %(objectname)"),
            git(root, "diff", "--cached", "--name-only"))


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A git repo on branch `main` with an identity set and one initial commit."""
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "config", "user.name", "Test User")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("test repo\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-m", "initial commit")
    return tmp_path


def run_mw(root: Path, *args: str):
    """Run the mw CLI in-process from `root`; returns (exit_code, stdout_text)."""
    import io
    import sys

    from masterwork import cli

    buf, old = io.StringIO(), sys.stdout
    sys.stdout = buf
    try:
        code = cli.main(list(args), cwd=root)
    finally:
        sys.stdout = old
    return code, buf.getvalue()


@pytest.fixture
def initialized(git_repo: Path) -> Path:
    """git_repo with the project layout written and nothing committed."""
    from masterwork import project

    project.scaffold(git_repo)
    return git_repo


@pytest.fixture
def feature_pkg(initialized: Path) -> Path:
    """`initialized` plus a feature package `export-csv`."""
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export to CSV")
    assert code == 0, out
    return initialized


def card(task_id: str, needs=("`package:spec.md` what was agreed",), touches=("`src/app.py`",),
         task="Build this part of the change.", done="- Its tests pass.") -> str:
    """One task card for a production plan, in the form `mw` accepts."""
    return ("## %s\n\n### Task\n%s\n\n### Needs\n%s\n\n### Touches\n%s\n\n### Done when\n%s\n"
            % (task_id, task, "\n".join("- %s" % n for n in needs), "\n".join("- %s" % t for t in touches), done))


def cards(*task_ids: str) -> str:
    """One card for each task id, in the order given."""
    return "\n".join(card(task_id) for task_id in task_ids)
