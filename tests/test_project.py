from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, git_state, run_mw

from masterwork import GuardError, package, project
from masterwork.canon import load_index


def test_scaffold_writes_layout_without_committing(git_repo):
    (git_repo / ".gitignore").write_text("node_modules/\n")
    before = git_state(git_repo)
    p = project.scaffold(git_repo)
    assert git_state(git_repo) == before
    assert p.config.read_text(encoding="utf-8").strip() == "schema_version: 1"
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


# --- the write helpers: nothing under the project is written, made or removed through a link ---

MARKER = "zzoutsidezz\n"


@pytest.fixture
def outside(tmp_path_factory):
    """A folder outside the project, holding one file with a marker."""
    d = tmp_path_factory.mktemp("outside")
    (d / "held.md").write_text(MARKER, encoding="utf-8")
    return d


def _held(folder):
    return sorted((f.relative_to(folder).as_posix(), f.read_bytes() if f.is_file() else None)
                  for f in folder.rglob("*"))


def test_create_own_writes_a_new_file_and_never_replaces_one(tmp_path):
    target = tmp_path / ".masterwork" / "new.md"
    target.parent.mkdir()
    project.create_own(tmp_path, target, b"first\n")
    assert target.read_bytes() == b"first\n"
    with pytest.raises(project.Unwritable) as caught:
        project.create_own(tmp_path, target, b"second\n")
    assert (caught.value.reason, caught.value.path) == ("exists", target)
    assert target.read_bytes() == b"first\n"


@pytest.mark.parametrize("linked", [".masterwork", ".masterwork/briefs", ".masterwork/briefs/new.md"])
def test_create_own_refuses_a_link_at_any_part(tmp_path, outside, linked):
    target = tmp_path / ".masterwork" / "briefs" / "new.md"
    link = tmp_path / linked
    link.parent.mkdir(parents=True, exist_ok=True)
    if linked.endswith(".md"):
        link.symlink_to(outside / "held.md")
    else:
        link.symlink_to(outside, target_is_directory=True)
    (outside / "briefs").mkdir(exist_ok=True)
    before = _held(outside)
    with pytest.raises(project.Unwritable) as caught:
        project.create_own(tmp_path, target, b"x\n")
    assert (caught.value.reason, caught.value.path) == ("link", link)
    assert _held(outside) == before


def test_create_own_refuses_a_dangling_link_and_makes_nothing_where_it_points(tmp_path, outside):
    target = tmp_path / ".masterwork" / "new.md"
    target.parent.mkdir()
    target.symlink_to(outside / "made.md")
    with pytest.raises(project.Unwritable) as caught:
        project.create_own(tmp_path, target, b"x\n")
    assert caught.value.reason == "link" and not (outside / "made.md").exists()


def test_create_own_never_opens_a_fifo(tmp_path):
    import os

    target = tmp_path / ".masterwork" / "new.md"
    target.parent.mkdir()
    os.mkfifo(str(target))  # opening it to write would block until a reader came
    with pytest.raises(project.Unwritable) as caught:
        project.create_own(tmp_path, target, b"x\n")
    assert caught.value.reason == "exists"


def test_make_own_dir_makes_each_missing_part(tmp_path):
    folder = tmp_path / ".masterwork" / "briefs" / "explorations"
    project.make_own_dir(tmp_path, folder)
    assert folder.is_dir() and not folder.is_symlink()
    project.make_own_dir(tmp_path, folder)  # a folder already there is fine
    assert folder.is_dir()


@pytest.mark.parametrize("linked", [".masterwork", ".masterwork/briefs", ".masterwork/briefs/explorations"])
@pytest.mark.parametrize("dangling", [False, True], ids=["to-a-folder", "dangling"])
def test_make_own_dir_refuses_a_link_at_any_part(tmp_path, outside, linked, dangling):
    link = tmp_path / linked
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside / "gone" if dangling else outside, target_is_directory=True)
    before = _held(outside)
    with pytest.raises(project.Unwritable) as caught:
        project.make_own_dir(tmp_path, tmp_path / ".masterwork" / "briefs" / "explorations")
    assert (caught.value.reason, caught.value.path) == ("link", link)
    assert _held(outside) == before and not (outside / "gone").exists()


@pytest.mark.parametrize("kind", ["file", "fifo"])
def test_make_own_dir_refuses_a_part_that_is_not_a_folder(tmp_path, kind):
    import os

    part = tmp_path / ".masterwork"
    if kind == "fifo":
        os.mkfifo(str(part))
    else:
        part.write_text("a file\n", encoding="utf-8")
    with pytest.raises(project.Unwritable) as caught:
        project.make_own_dir(tmp_path, part / "briefs")
    assert (caught.value.reason, caught.value.path) == ("not-folder", part)


def test_remove_own_removes_only_a_regular_file_with_no_link_on_its_path(tmp_path, outside):
    import os

    local = tmp_path / ".masterwork"
    local.mkdir()
    pointer = local / "current"
    pointer.write_text("x\n", encoding="utf-8")
    assert project.remove_own(tmp_path, pointer) is True and not os.path.lexists(str(pointer))
    assert project.remove_own(tmp_path, pointer) is False  # nothing there
    pointer.symlink_to(outside / "held.md")
    assert project.remove_own(tmp_path, pointer) is False and pointer.is_symlink()
    pointer.unlink()
    os.mkfifo(str(pointer))
    assert project.remove_own(tmp_path, pointer) is False and os.path.lexists(str(pointer))
    pointer.unlink()
    local.rmdir()
    local.symlink_to(outside, target_is_directory=True)
    (outside / "current").write_text("x\n", encoding="utf-8")
    assert project.remove_own(tmp_path, pointer) is False
    assert (outside / "current").read_text(encoding="utf-8") == "x\n"


@pytest.mark.parametrize("reason,part,again,undone,said", [
    ("link", ".masterwork/briefs", None, None,
     ".masterwork/briefs is a symbolic link, or sits under one. Masterwork writes only real files inside the "
     "project. Replace it with a real file or folder, then run the same command again."),
    ("link", ".masterwork/packages/demo/card.md", "mw production start demo", "production was not started",
     ".masterwork/packages/demo/card.md is a symbolic link, or sits under one. Masterwork writes only real files "
     "inside the project. Replace it with a real file or folder, then run mw production start demo again."),
    ("link", ".masterwork", None, None,
     ".masterwork is a symbolic link: Masterwork keeps its working files in a real folder at the top of the "
     "project. Replace the link with a real folder, then run the same command again."),
    ("not-regular", ".masterwork/current", None, None,
     ".masterwork/current is not a regular file. Replace it with a text file, then run the same command again."),
    ("not-folder", ".masterwork/briefs", None, None,
     ".masterwork/briefs is not a folder. Replace it with a folder, then run the same command again."),
    ("exists", ".masterwork/briefs/B-0001-x.md", None, None,
     ".masterwork/briefs/B-0001-x.md already exists, so it was not replaced. Move it aside, then run the same "
     "command again."),
    ("failed", ".masterwork/current", None, None,
     "mw could not write .masterwork/current. Check that the folder can be written to, then run the same command "
     "again."),
    ("failed", ".masterwork/current", "mw production note demo api", "no note was added",
     "mw could not write .masterwork/current, so no note was added. Check that the folder can be written to, then "
     "run mw production note demo api again."),
])
def test_refuse_unwritable_names_the_part_relative_to_the_project(tmp_path, reason, part, again, undone, said):
    exc = project.Unwritable(reason, tmp_path / part)
    refusal = project.refuse_unwritable(tmp_path, exc, again, undone)
    assert isinstance(refusal, GuardError) and str(refusal) == said
    assert str(tmp_path) not in str(refusal)


def test_the_documents_index_template_uses_plain_words():
    """A project's first finish copies this file into the person's own project (brief B-0029)."""
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "plugin" / "templates" / "canon" / "index.md").read_text()
    body = text.split("---\n", 2)[2]
    assert "artifact" not in body.lower()
    assert "# Project documents\n" in body and "the state of each project document in" in body
