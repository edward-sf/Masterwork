from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, git_state, run_mw

from masterwork import GuardError, package, project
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


@pytest.mark.parametrize("ignore", [None, "node_modules/\n"])
def test_local_folder_ignores_itself(git_repo, ignore):
    if ignore is not None:
        (git_repo / ".gitignore").write_text(ignore)
        git(git_repo, "add", "-A")
        git(git_repo, "commit", "-m", "ignore")
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert (git_repo / ".masterwork" / ".gitignore").read_text() == "*\n"
    assert git(git_repo, "status", "--porcelain", "--untracked-files=all") == ""
    own = git_repo / ".gitignore"
    assert (own.read_text() if own.exists() else None) == ignore


def test_an_existing_local_gitignore_is_left_alone(git_repo):
    local = git_repo / ".masterwork"
    local.mkdir()
    (local / ".gitignore").write_text("notes/\n")
    assert project.ensure_local(git_repo) == local
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert (local / ".gitignore").read_text() == "notes/\n"


def test_a_local_gitignore_that_is_a_dangling_link_is_not_written_through(tmp_path):
    local = tmp_path / ".masterwork"
    local.mkdir()
    (local / ".gitignore").symlink_to(tmp_path / "elsewhere")
    project.ensure_local(tmp_path)
    assert not (tmp_path / "elsewhere").exists()


def test_root_is_found_from_a_subfolder_and_outside_git(git_repo, tmp_path_factory):
    deep = git_repo / "src" / "deep"
    deep.mkdir(parents=True)
    assert project.find_root(deep) == git_repo
    for marker in (".masterwork", "masterwork/config.yaml"):
        plain = tmp_path_factory.mktemp("plain")
        if marker.endswith(".yaml"):
            (plain / "masterwork").mkdir()
            (plain / marker).write_text("schema_version: 1\n")
        else:
            (plain / marker).mkdir()
        (plain / "a").mkdir()
        assert project.find_root(plain / "a") == plain, marker
    bare = tmp_path_factory.mktemp("bare") / "x"
    bare.mkdir()
    assert project.find_root(bare) == bare


def test_commands_from_a_subfolder_use_the_projects_workfiles(git_repo):
    (git_repo / "src").mkdir()
    assert run_mw(git_repo / "src", "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert package.dir_for(git_repo, "x").is_dir() and not (git_repo / "src" / ".masterwork").exists()


def test_the_per_user_state_folder_does_not_make_home_a_project(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".masterwork").mkdir(parents=True)
    (home / ".masterwork" / "onboarded").write_text("")
    (home / "notes").mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    assert project.find_root(home / "notes") == home / "notes"
    assert project.find_root(home) == home


def test_nothing_under_masterwork_before_finish(git_repo):
    for args in (("package", "create", "x", "--kind", "feature", "--title", "t"),
                 ("package", "advance", "shaping"),
                 ("screening", "record", "security-engineer", "clear", "ok"),
                 ("screening", "record", "privacy-engineer", "clear", "ok"),
                 ("canon", "set-state", "DESIGN.md", "present"),
                 ("canon", "amend", "canon:DESIGN.md#colour"),
                 ("package", "advance", "approved")):
        code, out = run_mw(git_repo, *args)
        assert code == 0, out
    assert not (git_repo / "masterwork").exists()


def test_scaffold_twice_refused(git_repo):
    project.scaffold(git_repo)
    with pytest.raises(GuardError):
        project.scaffold(git_repo)


def test_usage_error_exit_1(git_repo):
    code, out = run_mw(git_repo, "bogus")
    assert code == 1 and "usage" in out
