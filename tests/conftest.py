from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A git repo on branch `main` with an identity set and one initial commit."""
    _git(tmp_path, "init", "-b", "main")
    _git(tmp_path, "config", "user.name", "Test User")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "README.md").write_text("test repo\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-m", "initial commit")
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
    """git_repo after scaffold plus a test-only direct commit to main."""
    from masterwork import gitops, project

    project.scaffold(git_repo, "main")
    gitops.commit_paths(git_repo, [git_repo / "masterwork", git_repo / ".gitignore"], "test: scaffold")
    return git_repo


@pytest.fixture
def feature_pkg(initialized: Path) -> Path:
    """`initialized` plus a feature package `export-csv`, checked out on masterwork/export-csv."""
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export to CSV")
    assert code == 0, out
    return initialized
