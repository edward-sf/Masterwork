"""What a build changed, worked out from two looks at the files a card lists: with git and without."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from conftest import git
from masterwork import GitError, changes, gitops

MARKER = "zzmarkerzz"


def sha(text):
    return "sha256:%s" % hashlib.sha256(text.encode("utf-8")).hexdigest()


def put(root, rel, text="x\n"):
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


@pytest.fixture
def tree(tmp_path):
    put(tmp_path, "src/app.py", "one\n")
    put(tmp_path, "src/util/io.py", "two\n")
    put(tmp_path, "tests/test_app.py", "three\n")
    put(tmp_path, "README.md", "four\n")
    return tmp_path


# --- a look at a card's Touches ---

def test_a_look_hashes_every_file_under_touches(tree):
    found = changes.look(tree, ["src/", "README.md", "docs/not-there-yet.md"])
    assert found.entries == {"src/app.py": sha("one\n"), "src/util/io.py": sha("two\n"), "README.md": sha("four\n")}
    assert found.complete and found.unrecorded == [] and found.private == 0


def test_a_look_never_follows_a_link(tree, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    put(outside, "secret.txt", MARKER)
    put(outside, "dir/inner.txt", MARKER)
    (tree / "src" / "link.txt").symlink_to(outside / "secret.txt")
    (tree / "src" / "linked").symlink_to(outside / "dir", target_is_directory=True)
    (tree / "vendor").symlink_to(outside / "dir", target_is_directory=True)
    found = changes.look(tree, ["src/", "vendor/", "vendor/inner.txt"])
    assert found.entries["src/link.txt"].startswith("link:") and found.entries["src/linked"].startswith("link:")
    assert found.entries["vendor"] == found.entries["vendor/inner.txt"]  # sits under a link: the link is noted
    assert not [path for path in found.entries if path.startswith(("src/linked/", "vendor/"))
                and path != "vendor/inner.txt"]
    assert sha(MARKER) not in found.entries.values()  # nothing behind a link was read
    (tree / "src" / "link.txt").unlink()
    (tree / "src" / "link.txt").symlink_to(outside / "dir" / "inner.txt")
    again = changes.look(tree, ["src/"])
    assert again.entries["src/link.txt"] != found.entries["src/link.txt"]  # where it points is what is noted


def test_a_look_never_opens_what_is_not_a_regular_file(tree):
    os.mkfifo(str(tree / "src" / "pipe"))
    os.mkfifo(str(tree / "named-pipe"))
    found = changes.look(tree, ["src/", "named-pipe"])  # would block for ever if either were opened
    assert found.entries["src/pipe"] == found.entries["named-pipe"] == "other"


def test_cache_folders_are_skipped(tree):
    for folder in changes.SKIPPED:
        put(tree, "src/%s/thing.bin" % folder)
        put(tree, "src/util/%s/thing.bin" % folder)
    assert sorted(changes.look(tree, ["src/"]).entries) == ["src/app.py", "src/util/io.py"]
    assert changes.SKIPPED == (".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".venv",
                               "node_modules")


def test_a_look_over_the_file_cap_is_incomplete(tree):
    for n in range(6):
        put(tree, "src/many/f%d.txt" % n)
    assert changes.look(tree, ["src/"], max_entries=8).complete
    found = changes.look(tree, ["src/"], max_entries=7)
    assert (found.complete, found.problem, len(found.entries)) == (False, "entries", 7)
    assert (changes.MAX_ENTRIES, changes.MAX_BYTES) == (1000, 256 * 1024 * 1024)


def test_a_look_over_the_byte_cap_is_incomplete(tree):
    put(tree, "src/big.bin", "b" * 5000)
    assert changes.look(tree, ["src/"], max_bytes=5008).complete
    found = changes.look(tree, ["src/"], max_bytes=5007)
    assert (found.complete, found.problem) == (False, "bytes")


@pytest.mark.parametrize("name", ["bad​name.py", "bell\x07.py", "back\\slash.py", "rtl‮.py"])
def test_a_name_that_does_not_print_makes_a_look_incomplete(tree, name):
    put(tree, "src/%s" % name)
    found = changes.look(tree, ["src/"])
    assert (found.complete, found.problem) == (False, "names")
    assert found.unrecorded == ["src/%s" % name] and "src/%s" % name not in found.entries
    assert sorted(found.entries) == ["src/app.py", "src/util/io.py"]


def test_a_name_that_is_not_utf8_makes_a_look_incomplete(tree):
    try:
        with open(os.path.join(os.fsencode(str(tree / "src")), b"caf\xe9.py"), "wb") as f:
            f.write(b"x")
    except OSError:
        pytest.skip("this file system takes only UTF-8 names")
    found = changes.look(tree, ["src/"])
    assert found.problem == "names" and len(found.unrecorded) == 1
    record = changes.unrecorded_record("store", 3, [found])
    assert changes.dumps(record).isascii()  # written escaped, so nothing hidden survives into the file


def test_a_path_holding_the_root_or_home_makes_a_look_incomplete(tree, monkeypatch):
    monkeypatch.setattr(os.path, "expanduser", lambda path: "/home/someone" if path == "~" else path)
    put(tree, "src/copied%s/a.py" % str(tree))
    put(tree, "src/home/someone/b.py")
    found = changes.look(tree, ["src/"])
    assert (found.problem, found.private, found.unrecorded) == ("private", 2, [])
    assert not [path for path in found.entries if str(tree) in path or "/home/someone" in path]
    record = changes.unrecorded_record("store", 3, [found])
    assert record == {"schema_version": 1, "task": "store", "step": 3, "names": [], "private": 2}
    assert changes.unrecorded_record("store", 3, [changes.look(tree, ["README.md"])]) is None


def test_changes_list_added_changed_and_removed(tree):
    before = changes.look(tree, ["src/", "tests/"]).entries
    put(tree, "src/app.py", "one, changed\n")
    put(tree, "src/new.py", "new\n")
    (tree / "tests" / "test_app.py").unlink()
    now = changes.look(tree, ["src/", "tests/"]).entries
    assert changes.changed(before, now) == [
        {"path": "src/app.py", "kind": "changed", "before": sha("one\n"), "after": sha("one, changed\n")},
        {"path": "src/new.py", "kind": "added", "before": None, "after": sha("new\n")},
        {"path": "tests/test_app.py", "kind": "removed", "before": sha("three\n"), "after": None}]
    assert changes.changed(now, now) == []


def test_records_hold_paths_kinds_and_hashes_only(tree):
    put(tree, "src/app.py", "the contents are %s\n" % MARKER)
    files = changes.look(tree, ["src/"])
    before = changes.before_record("store", 1, files, changes.look_at_settings(tree, ["src/"]),
                                   changes.look_through_git(tree, ["src/"]))
    put(tree, "src/app.py", "%s again\n" % MARKER)
    now = changes.look(tree, ["src/"]).entries
    record = changes.change_record("store", 2, 1, now, changes.changed(files.entries, now))
    for written in (changes.dumps(before), changes.dumps(record)):
        text = written.decode("ascii")
        assert MARKER not in text and str(tree) not in text
        assert changes.loads(written) == json.loads(text)
    assert sorted(before) == ["files", "outside", "schema_version", "step", "task", "watched"]
    assert before["outside"] == {"complete": True, "problem": None, "entries": {}, "git": False}
    assert sorted(record) == ["before_step", "changed", "schema_version", "step", "task", "tree_sha256"]
    assert sorted(record["changed"][0]) == ["after", "before", "kind", "path"]
    assert changes.loads(b"not json") is None and changes.loads(b"[1]") is None


def test_the_tree_hash_ignores_order():
    a = {"b.py": "sha256:2", "a.py": "sha256:1"}
    b = {"a.py": "sha256:1", "b.py": "sha256:2"}
    assert changes.tree_sha256(a) == changes.tree_sha256(b) != changes.tree_sha256({"a.py": "sha256:1"})
    assert len(changes.tree_sha256({})) == 64


def test_a_respelled_touches_item_is_not_counted_twice(tree):
    if not (tree / "SRC" / "APP.PY").exists():
        pytest.skip("this file system tells one spelling from another")
    found = changes.look(tree, ["src/", "SRC/APP.PY", "Src/Util/"])
    assert sorted(found.entries) == ["src/app.py", "src/util/io.py"]
    assert changes.scope(tree, ["SRC/APP.PY", "Src/Util/", "docs/New.md"]) == ["src/app.py", "src/util", "docs/New.md"]


def test_under_means_the_item_or_inside_it():
    items = ["src", "README.md"]
    assert changes.under("src", items) and changes.under("src/a/b.py", items) and changes.under("README.md", items)
    assert not changes.under("srcs/a.py", items) and not changes.under("README.md.bak", items)
    assert not changes.under("docs/README.md", items)


# --- the agent settings files ---

def test_the_agent_settings_files_are_looked_at_with_or_without_git(tree):
    assert changes.WATCHED == (".claude/", ".mcp.json", "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
    assert changes.look_at_settings(tree, ["src/"]).entries == {}
    put(tree, ".claude/settings.local.json", "{}")
    put(tree, ".claude/agents/helper.md", "a")
    put(tree, ".claude/worktrees/feature/src/app.py", "a whole checkout")
    put(tree, ".mcp.json", "{}")
    put(tree, "CLAUDE.md", "c")
    put(tree, "AGENTS.md", "a")
    found = changes.look_at_settings(tree, ["src/"])
    assert sorted(found.entries) == [".claude/agents/helper.md", ".claude/settings.local.json", ".mcp.json",
                                     "AGENTS.md", "CLAUDE.md"]
    assert found.complete


def test_a_settings_file_the_card_lists_is_left_to_the_cards_own_look(tree):
    put(tree, ".claude/settings.json", "{}")
    put(tree, ".claude/agents/helper.md", "a")
    put(tree, "CLAUDE.md", "c")
    assert sorted(changes.look_at_settings(tree, ["CLAUDE.md", ".claude/agents/"]).entries) == [
        ".claude/settings.json"]
    assert changes.look_at_settings(tree, [".claude/", "CLAUDE.md"]).entries == {}


def test_the_settings_look_has_its_own_caps(tree, monkeypatch):
    assert changes.WATCHED_MAX_BYTES == 64 * 1024 * 1024
    for n in range(5):
        put(tree, ".claude/commands/c%d.md" % n)
    monkeypatch.setattr(changes, "MAX_ENTRIES", 4)
    assert changes.look_at_settings(tree, []).problem == "entries"
    monkeypatch.setattr(changes, "MAX_ENTRIES", 1000)
    monkeypatch.setattr(changes, "WATCHED_MAX_BYTES", 3)
    assert changes.look_at_settings(tree, []).problem == "bytes"


# --- the look through git ---

@pytest.fixture
def repo(git_repo):
    put(git_repo, "src/app.py", "one\n")
    put(git_repo, "docs/guide.md", "guide\n")
    put(git_repo, ".gitignore", "ignored.txt\n.env\n")
    git(git_repo, "add", "-A")
    git(git_repo, "commit", "-m", "files")
    return git_repo


def test_works_outside_a_git_repository(tree):
    found = changes.look_through_git(tree, ["src/"])
    assert (found.git, found.complete, found.entries) == (False, True, {})


def test_the_outside_look_finds_a_new_tracked_change(repo):
    before = changes.look_through_git(repo, ["src/"])
    assert (before.git, before.complete, before.entries) == (True, True, {})
    put(repo, "docs/guide.md", "guide, edited\n")
    put(repo, "src/app.py", "under Touches, so not this look's business\n")
    now = changes.look_through_git(repo, ["src/"])
    assert now.entries == {"docs/guide.md": sha("guide, edited\n")}
    assert changes.differing(before.entries, now.entries) == ["docs/guide.md"]


def test_the_outside_look_finds_a_new_untracked_file(repo):
    before = changes.look_through_git(repo, ["src/"])
    put(repo, "notes/new.txt", "n")
    put(repo, "src/new.py", "n")
    now = changes.look_through_git(repo, ["src/"])
    assert changes.differing(before.entries, now.entries) == ["notes/new.txt"]


def test_the_outside_look_ignores_ignored_files(repo):
    before = changes.look_through_git(repo, ["src/"])
    put(repo, "ignored.txt", "i")
    put(repo, ".env", "SECRET=%s" % MARKER)
    assert changes.look_through_git(repo, ["src/"]).entries == before.entries == {}


def test_the_outside_look_finds_a_further_change_to_a_file_already_changed(repo):
    put(repo, "docs/guide.md", "the person's own edit\n")
    before = changes.look_through_git(repo, ["src/"])
    assert before.entries == {"docs/guide.md": sha("the person's own edit\n")}
    put(repo, "docs/guide.md", "and one more\n")
    assert changes.differing(before.entries, changes.look_through_git(repo, ["src/"]).entries) == ["docs/guide.md"]


def test_the_outside_look_finds_a_change_undone(repo):
    put(repo, "docs/guide.md", "the person's own edit\n")
    put(repo, "notes/new.txt", "n")
    before = changes.look_through_git(repo, ["src/"])
    put(repo, "docs/guide.md", "guide\n")       # put back as committed: no longer listed
    (repo / "notes" / "new.txt").unlink()
    assert changes.differing(before.entries, changes.look_through_git(repo, ["src/"]).entries) == [
        "docs/guide.md", "notes/new.txt"]


def test_the_outside_look_never_counts_the_persons_earlier_changes(repo):
    put(repo, "docs/guide.md", "the person's own edit\n")
    put(repo, "notes/new.txt", "n")
    (repo / "README.md").unlink()               # a tracked file the person deleted
    before = changes.look_through_git(repo, ["src/"])
    assert before.entries["README.md"] == "absent"
    put(repo, "src/app.py", "the build's change\n")
    assert changes.differing(before.entries, changes.look_through_git(repo, ["src/"]).entries) == []


def test_the_outside_look_leaves_masterworks_own_folder_out(repo):
    put(repo, ".masterwork/packages/x/factory/t/build.md", "b")  # even where the folder does not ignore itself
    put(repo, ".masterworks/other.txt", "o")
    assert sorted(changes.look_through_git(repo, ["src/"]).entries) == [".masterworks/other.txt"]


def test_the_outside_look_opens_nothing_through_a_link_or_outside_the_project(repo, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    put(outside, "secret.txt", MARKER)
    (repo / "docs" / "link.txt").symlink_to(outside / "secret.txt")
    found = changes.look_through_git(repo, ["src/"])
    assert found.entries == {"docs/link.txt": "listed"}
    put(repo, "pkg/inner/a.txt", "a")
    inner = changes.look_through_git(repo / "pkg", ["inner/"])  # a project below the top of its repository
    assert inner.git and inner.complete
    assert "listed" in inner.entries.values() and sha(MARKER) not in inner.entries.values()
    assert all(key.startswith(changes.UNNAMED) for key, value in inner.entries.items() if value == "listed")


def test_a_name_git_lists_that_may_not_be_written_is_only_counted(repo, monkeypatch):
    monkeypatch.setattr(os.path, "expanduser", lambda path: "/home/someone" if path == "~" else path)
    put(repo, "docs/bad​name.md", "b")
    put(repo, "docs/home/someone/x.md", "h")
    found = changes.look_through_git(repo, ["src/"])
    assert len(found.entries) == 2 and all(key.startswith(changes.UNNAMED) for key in found.entries)
    record = changes.outside_record("store", 4, list(found.entries) + ["docs/guide.md", "docs/guide.md"])
    assert record == {"schema_version": 1, "task": "store", "step": 4, "paths": ["docs/guide.md"], "unnamed": 2}
    assert "\\u200b" not in changes.dumps(record).decode("ascii") and b"someone" not in changes.dumps(record)


def test_the_outside_look_is_incomplete_past_its_cap(repo, monkeypatch):
    monkeypatch.setattr(changes, "MAX_STATUS", 2)
    for n in range(3):
        put(repo, "notes/n%d.txt" % n)
    found = changes.look_through_git(repo, ["src/"])
    assert (found.git, found.complete, found.problem, found.entries) == (True, False, "git-entries", {})
    assert changes.look_through_git(repo, ["src/", "notes/"]).complete is False  # the cap counts what git lists


def test_git_status_runs_without_optional_locks(repo, monkeypatch):
    seen = {}
    real = gitops.subprocess.run

    def run(command, **kwargs):
        seen[command[1]] = (tuple(command), kwargs["env"].get("GIT_OPTIONAL_LOCKS"))
        return real(command, **kwargs)

    monkeypatch.setattr(gitops.subprocess, "run", run)
    changes.look_through_git(repo, ["src/"])
    assert seen["status"] == (("git", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"), "0")
    assert seen["rev-parse"][1] == "0"


def test_a_git_error_is_noted_without_gits_text(repo, monkeypatch):
    real = gitops.run

    def run(root, *args):
        if args[0] == "status":
            raise GitError("fatal: %s" % MARKER)
        return real(root, *args)

    monkeypatch.setattr(gitops, "run", run)
    found = changes.look_through_git(repo, ["src/"])
    assert (found.git, found.complete, found.problem, found.entries) == (True, False, "git-error", {})


def test_a_name_that_is_not_utf8_from_git_is_noted_without_the_name(repo, monkeypatch):
    real = gitops.subprocess.run

    def run(command, **kwargs):
        if command[1] == "status":
            raise UnicodeDecodeError("utf-8", b"\xe9" + MARKER.encode(), 0, 1, "invalid start byte")
        return real(command, **kwargs)

    monkeypatch.setattr(gitops.subprocess, "run", run)
    with pytest.raises(gitops.NotText) as exc:
        gitops.run(repo, "status")
    assert MARKER not in str(exc.value)
    found = changes.look_through_git(repo, ["src/"])
    assert (found.git, found.complete, found.problem) == (True, False, "git-text")


def test_a_name_that_does_not_print_and_holds_a_full_path_is_only_counted(tree, monkeypatch):
    monkeypatch.setattr(os.path, "expanduser", lambda path: "/home/someone" if path == "~" else path)
    put(tree, "src/home/someone/bad​name.py")
    put(tree, "src/bell\x07%s/a.py" % str(tree))
    found = changes.look(tree, ["src/"])
    assert (found.private, found.unrecorded, found.problem) == (2, [], "private")
    record = changes.unrecorded_record("store", 3, [found])
    assert (record["names"], record["private"]) == ([], 2)
    written = changes.dumps(record).decode("ascii")
    assert "someone" not in written and str(tree) not in written


def test_past_the_byte_cap_the_look_through_git_only_notes_a_file(repo, monkeypatch):
    put(repo, "notes/a.txt", "aaaa")
    put(repo, "notes/b.txt", "bbbb")
    put(repo, "notes/c.txt", "cccc")
    monkeypatch.setattr(changes, "MAX_BYTES", 6)
    found = changes.look_through_git(repo, ["src/"])
    assert (found.complete, found.problem) == (True, None)  # the look goes on: only the hashing stops
    assert found.entries == {"notes/a.txt": sha("aaaa"), "notes/b.txt": "unread", "notes/c.txt": "unread"}
    again = changes.look_through_git(repo, ["src/"])
    assert changes.differing(found.entries, again.entries) == []  # the same files are hashed each time


def test_the_outside_look_skips_cache_folders(repo):
    before = changes.look_through_git(repo, ["src/"])
    for folder in changes.SKIPPED:
        if folder != ".git":
            put(repo, "docs/%s/thing.bin" % folder)
            put(repo, "%s/thing.bin" % folder)
    put(repo, "docs/not_a_cache/thing.bin")
    now = changes.look_through_git(repo, ["src/"])
    assert changes.differing_outside(before.entries, now.entries) == ["docs/not_a_cache/thing.bin"]


def test_a_file_that_goes_past_the_cap_between_looks_is_not_a_change(repo, monkeypatch):
    put(repo, "notes/a.txt", "aaaa")
    put(repo, "notes/b.txt", "bbbb")
    before = changes.look_through_git(repo, ["src/"])
    assert before.entries["notes/b.txt"] == sha("bbbb")
    put(repo, "notes/a.txt", "aaaa and more")  # a real change, which also moves where the cap falls
    monkeypatch.setattr(changes, "MAX_BYTES", 14)
    now = changes.look_through_git(repo, ["src/"])
    assert now.entries["notes/b.txt"] == "unread"
    assert changes.differing_outside(before.entries, now.entries) == ["notes/a.txt"]  # b was not touched
    (repo / "notes" / "b.txt").unlink()
    (repo / "notes" / "b.txt").symlink_to(repo / "notes" / "a.txt")  # a file that became a link is a change
    assert "notes/b.txt" in changes.differing_outside(before.entries, changes.look_through_git(repo, ["src/"]).entries)
