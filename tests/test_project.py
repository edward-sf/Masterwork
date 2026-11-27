from __future__ import annotations

import pytest
from conftest import git_state, run_mw

from masterwork import GuardError, project
from masterwork.canon import load_index
from masterwork.project import load_config


def test_scaffold_writes_layout_without_committing(git_repo):
    (git_repo / ".gitignore").write_text("node_modules/\n")
    before = git_state(git_repo)
    p = project.scaffold(git_repo)
    assert git_state(git_repo) == before
    assert load_config(git_repo) == {"schema_version": 1}
    assert [e.state for e in load_index(p.index)] == ["undecided"] * 7
    assert (git_repo / ".gitignore").read_text() == "node_modules/\n"
    assert p.decisions.is_dir()
    assert sorted(f.relative_to(git_repo).as_posix() for f in p.mw.rglob("*") if f.is_file()) == [
        "masterwork/canon/index.md", "masterwork/config.yaml"]


def test_scaffold_keeps_an_index_that_exists(git_repo):
    index = project.paths(git_repo).index
    index.parent.mkdir(parents=True)
    index.write_bytes(b"mine\n")
    project.scaffold(git_repo)
    assert index.read_bytes() == b"mine\n" and project.is_initialized(git_repo)


def test_index_or_template_prefers_the_projects_index(git_repo):
    template = project.TEMPLATES / "canon" / "index.md"
    assert project.index_or_template(git_repo) == template
    project.scaffold(git_repo)
    assert project.index_or_template(git_repo) == project.paths(git_repo).index


def test_commands_work_outside_a_git_repository(tmp_path):
    assert run_mw(tmp_path, "migrate", "check") == (0, "schema ok\n")
    code, out = run_mw(tmp_path, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert (code, out) == (0, "created package x\n")
    assert (tmp_path / "masterwork/packages/x/package.md").is_file() and not (tmp_path / ".git").exists()


def test_scaffold_twice_refused(git_repo):
    project.scaffold(git_repo)
    with pytest.raises(GuardError):
        project.scaffold(git_repo)


def test_usage_error_exit_1(git_repo):
    code, out = run_mw(git_repo, "bogus")
    assert code == 1 and "usage" in out
