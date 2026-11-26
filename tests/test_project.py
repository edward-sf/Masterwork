from __future__ import annotations

import pytest
from conftest import run_mw

from masterwork import GuardError, gitops, project
from masterwork.canon import load_index
from masterwork.project import load_config


def test_scaffold_writes_layout_without_committing(git_repo):
    before = gitops.rev(git_repo, "main")
    p = project.scaffold(git_repo, "main")
    assert gitops.rev(git_repo, "main") == before and not gitops.is_clean(git_repo)
    assert load_config(git_repo) == {"schema_version": 1, "default_branch": "main", "archive_delivered": True, "delivery": "pull-request"}
    assert [e.state for e in load_index(p.index)] == ["undecided"] * 7
    assert ".masterwork/" in (git_repo / ".gitignore").read_text()
    assert p.briefs.is_dir() and p.archive.is_dir()
    assert (p.decisions / ".gitkeep").exists() and (p.packages / ".gitkeep").exists()


def test_scaffold_twice_refused(git_repo):
    project.scaffold(git_repo, "main")
    with pytest.raises(GuardError):
        project.scaffold(git_repo, "main")


def test_default_branch_master(git_repo):
    gitops.run(git_repo, "branch", "-m", "main", "master")
    assert project.default_branch(git_repo) == "master"


def test_default_branch_detached_refused(git_repo):
    gitops.run(git_repo, "checkout", "--detach")
    with pytest.raises(GuardError, match="default branch"):
        project.default_branch(git_repo)


def test_configured_default_branch_wins(initialized):
    gitops.checkout(initialized, "feature-x", create_from="main")
    assert project.default_branch(initialized) == "main"


def test_outside_repo(tmp_path):
    code, out = run_mw(tmp_path, "migrate", "check")
    assert code == 1 and "not a git repository" in out


def test_usage_error_exit_1(git_repo):
    code, out = run_mw(git_repo, "bogus")
    assert code == 1 and "usage" in out
