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
SALT = bytes(range(32))  # the key for line hashes: 32 bytes, as `mw production start` makes them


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
    assert changes.changed(before, now) == [  # with no line hashes, no file has lines
        {"path": "src/app.py", "kind": "changed", "before": sha("one\n"), "after": sha("one, changed\n"),
         "lines": None},
        {"path": "src/new.py", "kind": "added", "before": None, "after": sha("new\n"), "lines": None},
        {"path": "tests/test_app.py", "kind": "removed", "before": sha("three\n"), "after": None, "lines": None}]
    assert changes.changed(now, now) == []


def test_records_hold_paths_kinds_and_hashes_only(tree):
    put(tree, "src/app.py", "the contents are %s\nkept\n" % MARKER)
    files = changes.look(tree, ["src/"], salt=SALT)
    before = changes.before_record("store", 1, files, changes.look_at_settings(tree, ["src/"]),
                                   changes.look_through_git(tree, ["src/"]), changes.look_at_git(tree))
    put(tree, "src/app.py", "%s again\nkept\n" % MARKER)
    found = changes.look(tree, ["src/"], salt=SALT)
    now = found.entries
    record = changes.change_record("store", 2, 1, now, changes.changed(files.entries, now, files.lines, found.lines))
    hashed = set(files.lines.values()) | set(found.lines.values())
    for written in (changes.dumps(before), changes.dumps(record)):
        text = written.decode("ascii")
        assert MARKER not in text and str(tree) not in text
        assert not any(value[:16] in text for value in hashed)  # the line hashes are in neither record
        assert SALT.hex() not in text and changes.loads(written) == json.loads(text)
    assert sorted(before) == ["files", "git_state", "outside", "schema_version", "step", "task", "watched"]
    assert before["outside"] == {"complete": True, "problem": None, "entries": {}, "git": False}
    assert before["git_state"] == {"complete": True, "problem": None, "entries": {"where": changes.NO_GIT},
                                   "git": False}
    assert sorted(record) == ["before_step", "changed", "counted_from", "schema_version", "step", "task",
                              "tree_sha256"]
    assert record["counted_from"] == "task"
    assert sorted(record["changed"][0]) == ["after", "before", "kind", "lines", "path"]
    assert record["changed"][0]["lines"] == [{"from": 1, "to": 1, "removed": 1}]  # line numbers and counts only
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


# --- which lines changed ---

def numbered(count, start=1, word="line"):
    return ["%s %d\n" % (word, n) for n in range(start, start + count)]


def keyed(lines, salt=SALT):
    """What a look keeps for a file's lines: the first 16 hex characters of SHA-256 over the key and each line."""
    return "".join(hashlib.sha256(salt + line.encode("utf-8")).hexdigest()[:16] for line in lines)


def lines_of(root, old, new, rel="src/app.py"):
    """Write `old`, look, write `new`, look, and give the `lines` of the one changed entry."""
    put(root, rel, "".join(old))
    before = changes.look(root, [rel], salt=SALT)
    put(root, rel, "".join(new))
    now = changes.look(root, [rel], salt=SALT)
    found = changes.changed(before.entries, now.entries, before.lines, now.lines)
    assert [(entry["path"], entry["kind"]) for entry in found] == [(rel, "changed")]
    return found[0]["lines"]


def test_a_change_record_gives_the_lines_that_are_new_or_changed(tree):
    old = numbered(10)
    put(tree, "src/app.py", "".join(old))
    before = changes.look(tree, ["src/"], salt=SALT)
    assert before.lines["src/app.py"] == keyed(old) and len(before.lines["src/app.py"]) == 10 * 16
    new = old[:2] + ["line 3, changed\n"] + old[3:5] + ["new a\n", "new b\n", "new c\n"] + old[7:]
    put(tree, "src/app.py", "".join(new))
    put(tree, "src/added.py", "all of it new\n")
    now = changes.look(tree, ["src/"], salt=SALT)
    found = changes.changed(before.entries, now.entries, before.lines, now.lines)
    assert found == [
        {"path": "src/added.py", "kind": "added", "before": None, "after": sha("all of it new\n"), "lines": None},
        {"path": "src/app.py", "kind": "changed", "before": sha("".join(old)), "after": sha("".join(new)),
         "lines": [{"from": 3, "to": 3, "removed": 1}, {"from": 6, "to": 8, "removed": 2}]}]
    record = changes.change_record("store", 2, 1, now.entries, found)
    assert record["counted_from"] == "task" and record["changed"] == found
    assert changes.change_record("package", 9, 1, now.entries, found, counted_from="run")["counted_from"] == "run"
    # a file whose last line gains its line ending has that line changed, and no line past the end
    assert lines_of(tree, ["a\n", "b"], ["a\n", "b\n"]) == [{"from": 2, "to": 2, "removed": 1}]
    assert lines_of(tree, ["a\n"], ["a\n", "b\n", "c\n"]) == [{"from": 2, "to": 3, "removed": 0}]
    assert lines_of(tree, [], ["a\n"]) == [{"from": 1, "to": 1, "removed": 0}]  # an empty file has no lines
    # line endings are part of a line: \r\n is one ending, and changing it changes the line
    assert lines_of(tree, ["a\r\n", "b\r\n"], ["a\r\n", "c\r\n"]) == [{"from": 2, "to": 2, "removed": 1}]
    assert lines_of(tree, ["a\r\n", "b\r\n"], ["a\r\n", "b\n"]) == [{"from": 2, "to": 2, "removed": 1}]


def test_lines_taken_out_are_counted_where_they_stood(tree):
    old = numbered(8)
    assert lines_of(tree, old, old[:3] + old[5:]) == [{"after": 3, "removed": 2}]
    assert lines_of(tree, old, old[1:]) == [{"after": 0, "removed": 1}]           # the first line
    assert lines_of(tree, old, old[:6]) == [{"after": 6, "removed": 2}]           # the last two
    assert lines_of(tree, old, []) == [{"after": 0, "removed": 8}]                # every line
    assert lines_of(tree, old, old[:2] + old[3:6] + ["new\n"] + old[7:]) == [
        {"after": 2, "removed": 1}, {"from": 6, "to": 6, "removed": 1}]


def test_a_moved_line_is_listed(tree):
    old = numbered(10)
    moved = old[:2] + old[3:] + [old[2]]  # line 3 moved to the end
    assert lines_of(tree, old, moved) == [{"after": 2, "removed": 1}, {"from": 10, "to": 10, "removed": 0}]
    swapped = old[:4] + [old[5], old[4]] + old[6:]
    listed = lines_of(tree, old, swapped)
    assert listed and all("from" in entry or "after" in entry for entry in listed)
    shown = {n for entry in listed if "from" in entry for n in range(entry["from"], entry["to"] + 1)}
    assert shown & {5, 6}  # one of the two lines that changed places is listed as new where it now stands
    # where the file holds many lines alike, the move still shows: the lines it passed over are listed
    alike = ["pass\n"] * 6 + ["check()\n"] + ["pass\n"] * 6
    after = ["check()\n"] + ["pass\n"] * 12
    assert lines_of(tree, alike, after) == [{"after": 0, "removed": 6}, {"from": 2, "to": 7, "removed": 0}]


def _replay(old, new, entries):
    """Check `entries` against the two sides: in order, inside the file, and every line they leave out matched to
    an equal line of the other side, in order. Then nothing changed is left unlisted."""
    o = n = 0
    last_end = -1
    for entry in entries:
        assert set(entry) in ({"from", "to", "removed"}, {"after", "removed"}), entry
        assert entry["removed"] >= 0
        if "from" in entry:
            start, count = entry["from"] - 1, entry["to"] - entry["from"] + 1
            assert count >= 1 and entry["to"] <= len(new)
        else:
            start, count = entry["after"], 0
            assert entry["removed"] >= 1 and 0 <= start <= len(new)
        assert start > last_end, entries  # in order, none touching the one before
        while n < start:
            assert o < len(old) and old[o] == new[n], (old, new, entries)
            o, n = o + 1, n + 1
        o, n = o + entry["removed"], n + count
        assert o <= len(old)
        last_end = n
    assert old[o:] == new[n:], (old, new, entries)


def test_the_comparison_never_lists_too_little():
    import random
    rng = random.Random(20261202)
    for round_ in range(3000):
        letters = "abcdefghij"[:rng.choice((2, 3, 5, 10))]
        old = [rng.choice(letters) for _ in range(rng.randint(0, 40))]
        if round_ % 3 == 0:  # unrelated
            new = [rng.choice(letters) for _ in range(rng.randint(0, 40))]
        else:  # edited: lines changed, added, removed and moved
            new = list(old)
            for _ in range(rng.randint(1, 6)):
                at = rng.randint(0, len(new))
                what = rng.random()
                if what < 0.3:
                    new.insert(at, rng.choice(letters + "xyz"))
                elif what < 0.6 and at < len(new):
                    del new[at]
                elif what < 0.8 and at < len(new):
                    new[at] = rng.choice(letters + "xyz")
                elif new:
                    new.insert(at, new.pop(rng.randrange(len(new))))
        entries = changes._compare(old, new)
        _replay(old, new, entries)
        assert (entries == []) == (old == new)
    unique = ["u%d" % n for n in range(200)]
    for old, new in ((unique, unique[::-1]), (unique, unique[100:] + unique[:100]), (["a"] * 50, ["a"] * 49),
                     (unique, []), ([], unique), (unique, unique[:50] + ["x"] + unique[50:])):
        _replay(old, new, changes._compare(old, new))


def test_slow_shapes_finish_within_five_seconds(tmp_path):
    import time
    cap = changes.LINE_MAX_LINES
    unique = ["%016x" % n for n in range(cap)]
    shapes = [
        (["0" * 16] * cap, ["0" * 16] * (cap // 2) + ["1" * 16] + ["0" * 16] * (cap // 2 - 1)),  # all alike
        (["a", "b"] * (cap // 2), ["b", "a"] * (cap // 2)),                                     # two, shifted
        ([unique[n // 2] for n in range(cap)], [unique[n // 2] for n in range(cap)][::-1]),     # each twice
        (unique, unique[::-1]),                                                                 # reversed
        (unique, [line for block in range(49, -1, -1) for line in unique[block * 100:block * 100 + 100]]),
        (unique, unique[1::2] + unique[0::2]),                                                  # interleaved
    ]
    began = time.monotonic()
    for old, new in shapes:
        _replay(old, new, changes._compare(old, new))
    # a record full of files at the cap, hashed and compared as a pass does it
    count = changes.RECORD_MAX_LINES // cap
    for n in range(count):
        put(tmp_path, "src/f%02d.py" % n, "".join("%d %s\n" % (n, line) for line in unique))
    before = changes.look(tmp_path, ["src/"], salt=SALT)
    assert len(before.lines) == count
    for n in range(count):
        put(tmp_path, "src/f%02d.py" % n, "".join("%d %s\n" % (n, line) for line in unique[::-1]))
    now = changes.look(tmp_path, ["src/"], salt=SALT)
    found = changes.changed(before.entries, now.entries, before.lines, now.lines)
    assert len(found) == count and all(entry["lines"] for entry in found)
    assert time.monotonic() - began < 5


def test_a_carriage_return_inside_a_line_gives_null(tree):
    for old, new in ((["a\rb\n", "c\n"], ["a\rb\n", "d\n"]), (["a\n", "c\n"], ["a\rb\n", "c\n"]),
                     (["a\r", "c\n"], ["a\r", "d\n"]), (["a\r\r\n"], ["b\r\r\n"])):
        put(tree, "src/app.py", "".join(old))
        before = changes.look(tree, ["src/"], salt=SALT)
        put(tree, "src/app.py", "".join(new))
        now = changes.look(tree, ["src/"], salt=SALT)
        assert before.complete and now.complete and "src/app.py" in now.entries
        assert changes.changed(before.entries, now.entries, before.lines, now.lines)[0]["lines"] is None, (old, new)


def test_a_changed_file_with_no_line_found_changed_gives_null(tree):
    old, new = ["a\n", "b\n"], ["a\n", "b\n"]
    put(tree, "src/app.py", "".join(old))
    before = changes.look(tree, ["src/"], salt=SALT)
    after = dict(before.entries, **{"src/app.py": sha("something else\n")})  # the hash moved, the lines did not
    assert changes.changed(before.entries, after, before.lines, before.lines)[0]["lines"] is None
    # either side without line hashes: a run begun without a key, or a record that does not hold them
    assert changes.changed(before.entries, after, {}, before.lines)[0]["lines"] is None
    assert changes.changed(before.entries, after, before.lines, None)[0]["lines"] is None
    assert changes.changed(before.entries, after, {"src/app.py": "not hex"}, before.lines)[0]["lines"] is None


def test_a_binary_long_or_large_file_has_no_lines_and_the_look_is_still_complete(tree):
    cap, size = changes.LINE_MAX_LINES, changes.LINE_MAX_BYTES
    assert (cap, size, changes.RECORD_MAX_LINES) == (5000, 1024 * 1024, 200000)
    put(tree, "src/binary.py", "a\nb\x00c\n")
    put(tree, "src/at-cap.py", "x\n" * cap)
    put(tree, "src/past-cap.py", "x\n" * (cap + 1))
    put(tree, "src/at-size.py", "y" * (size - 1) + "\n")
    put(tree, "src/past-size.py", "y" * size + "\n")
    put(tree, "src/no-ending.py", "x\n" * (cap - 1) + "x")  # 5,000 lines, the last without its ending
    found = changes.look(tree, ["src/"], salt=SALT)
    assert found.complete and found.problem is None
    assert sorted(found.lines) == ["src/app.py", "src/at-cap.py", "src/at-size.py", "src/no-ending.py",
                                   "src/util/io.py"]
    for name in ("binary", "past-cap", "past-size"):  # each keeps its whole-file hash
        assert found.entries["src/%s.py" % name] == sha((tree / "src" / ("%s.py" % name)).read_text())
    assert changes.look(tree, ["src/"]).lines == {}  # with no key, no file has lines


def test_past_the_line_budget_a_file_has_no_lines(tree, monkeypatch):
    monkeypatch.setattr(changes, "RECORD_MAX_LINES", 10)
    put(tree, "src/a.py", "".join(numbered(6)))
    put(tree, "src/b.py", "".join(numbered(6)))
    put(tree, "src/c.py", "".join(numbered(3)))
    found = changes.look(tree, ["src/a.py", "src/b.py", "src/c.py"], salt=SALT)
    assert found.complete and sorted(found.entries) == ["src/a.py", "src/b.py", "src/c.py"]
    assert sorted(found.lines) == ["src/a.py", "src/c.py"]  # b would pass the budget; c still fits
    assert sum(len(value) // 16 for value in found.lines.values()) <= 10


NO_LINES = ["people.csv", "PEOPLE.CSV", "rows.tsv", "events.jsonl", "events.ndjson", "dump.sql", "db.dump",
            "server.log", "Server.LOG", "people.ldif", "card.vcf", "cal.ics", "mail.eml", "box.mbox", "cert.pem",
            "private.key", "PRIVATE.KEY", ".env", ".ENV", ".env.local", ".Env.Production", ".envrc", ".npmrc",
            ".netrc", ".pypirc", ".ssh/config", ".aws/credentials", "deep/.SSH/known_hosts",
            # the rest of the list a path the person's words name is refused for (S2), shared
            "id_rsa", "id_ed25519.pub", "cert.p12", "cert.PFX", "credentials.json", "api_Token.txt",
            ".gnupg/pubring.kbx"]


@pytest.mark.parametrize("name", NO_LINES)
def test_data_and_secret_files_get_no_line_hashes(tree, name):
    put(tree, "src/%s" % name, "a row about someone\n")
    found = changes.look(tree, ["src/"], salt=SALT)
    assert found.complete and found.entries["src/%s" % name] == sha("a row about someone\n")
    assert "src/%s" % name not in found.lines and "src/app.py" in found.lines


@pytest.mark.parametrize("name", ["settings.json", "config.yaml", "config.yml", "layout.xml", "environment.py",
                                  "keys.py", "logger.py", "csv_export.py", "README.md"])
def test_settings_and_code_files_do_get_line_hashes(tree, name):
    put(tree, "src/%s" % name, "a = 1\n")
    assert "src/%s" % name in changes.look(tree, ["src/"], salt=SALT).lines


def test_the_same_line_under_another_salt_has_another_hash(tree):
    put(tree, "src/app.py", "the same line\n")
    first = changes.look(tree, ["src/app.py"], salt=SALT).lines["src/app.py"]
    other = changes.look(tree, ["src/app.py"], salt=bytes(32)).lines["src/app.py"]
    assert len(first) == len(other) == 16 and first != other
    assert changes.look(tree, ["src/app.py"], salt=SALT).lines["src/app.py"] == first == keyed(["the same line\n"])
    assert first not in hashlib.sha256(b"the same line\n").hexdigest()  # never the line's plain hash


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
    assert record == {"schema_version": 1, "task": "store", "step": 4, "paths": ["docs/guide.md"], "unnamed": 2,
                      "settings": {}, "git": {}}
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


# --- git's own state ---

LABELS = {"where", "settings", "head", "refs", "staging", "index-flags"}


def commit(root, name="a.txt", text="x\n"):
    put(root, name, text)
    git(root, "add", "-A")
    git(root, "commit", "-m", "more")


def test_the_git_state_look_records_fixed_labels_and_no_path(git_repo):
    put(git_repo, "hooked/%s.txt" % MARKER)
    git(git_repo, "add", "-A")
    found = changes.look_at_git(git_repo)
    assert found.git and found.complete and set(found.entries) == LABELS
    text = json.dumps(found.as_record())
    assert MARKER not in text and str(git_repo) not in text and ".git" not in text
    assert all(len(value) == 64 for value in found.entries.values())
    assert changes.look_at_git(git_repo).entries == found.entries  # looking changes nothing


def test_without_git_the_state_is_one_fixed_value(tmp_path):
    found = changes.look_at_git(tmp_path)
    assert not found.git and found.complete and found.entries == {"where": changes.NO_GIT}


def _differs(root, change):
    before = changes.look_at_git(root).entries
    change()
    return changes.git_differing(before, changes.look_at_git(root).entries)


def test_a_commit_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: commit(git_repo)) == ["head", "refs", "staging"]


def test_a_branch_switch_changes_the_git_state(git_repo):
    git(git_repo, "branch", "other")
    assert _differs(git_repo, lambda: git(git_repo, "checkout", "-q", "other")) == ["head"]


def test_a_new_branch_or_tag_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: git(git_repo, "branch", "other")) == ["refs"]
    assert _differs(git_repo, lambda: git(git_repo, "tag", "v1")) == ["refs"]


def test_a_remote_ref_moving_leaves_the_git_state_alone(git_repo):
    head = git(git_repo, "rev-parse", "HEAD").strip()
    assert _differs(git_repo, lambda: git(git_repo, "update-ref", "refs/remotes/origin/main", head)) == []


def test_a_replace_ref_changes_the_git_state(git_repo):
    head = git(git_repo, "rev-parse", "HEAD").strip()
    assert _differs(git_repo, lambda: git(git_repo, "update-ref", "refs/replace/%s" % head, head)) == ["refs"]


def test_staging_a_file_changes_the_git_state(git_repo):
    put(git_repo, "new.txt")
    assert _differs(git_repo, lambda: git(git_repo, "add", "new.txt")) == ["staging"]


@pytest.mark.parametrize("flag", ["--assume-unchanged", "--skip-worktree"])
def test_an_index_flag_changes_the_git_state(git_repo, flag):
    assert _differs(git_repo, lambda: git(git_repo, "update-index", flag, "README.md")) == ["index-flags"]


def test_a_changed_git_config_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: git(git_repo, "config", "core.quotepath", "false")) == ["settings"]


def test_a_changed_exclude_file_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: put(git_repo, ".git/info/exclude", "*.log\n")) == ["settings"]


def test_a_grafts_file_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: put(git_repo, ".git/info/grafts", "")) == ["settings"]


def test_a_new_hook_changes_the_git_state(git_repo):
    assert _differs(git_repo, lambda: put(git_repo, ".git/hooks/pre-commit", "#!/bin/sh\n")) == ["settings"]


def test_gaining_or_losing_a_repository_changes_the_git_state(tmp_path):
    none = changes.look_at_git(tmp_path).entries
    git(tmp_path, "init", "-q")
    assert changes.git_differing(none, changes.look_at_git(tmp_path, none).entries) == ["where"]  # gained
    with_git = changes.look_at_git(tmp_path).entries
    assert changes.git_differing(with_git, none) == ["where"]                                     # lost


def test_an_unborn_branch_is_a_state_not_an_error(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    found = changes.look_at_git(tmp_path)
    assert found.git and found.complete and set(found.entries) == LABELS


def _calls(monkeypatch):
    seen, real = [], gitops.run

    def run(root, *args):
        seen.append(args)
        return real(root, *args)

    monkeypatch.setattr(gitops, "run", run)
    return seen


def test_gits_own_files_are_compared_before_any_command_that_reads_the_index(git_repo, monkeypatch):
    before = changes.look_at_git(git_repo).entries
    git(git_repo, "config", "core.quotepath", "false")
    seen = _calls(monkeypatch)
    found = changes.look_at_git(git_repo, before)
    assert changes.git_differing(before, found.entries) == ["settings"]
    assert [args[0] for args in seen if args[0] != "rev-parse"] == []  # no ls-files, and no status
    assert set(found.entries) == {"where", "settings"}                # it stopped there


def test_where_git_is_is_compared_before_any_file_under_it_is_opened(tmp_path, monkeypatch):
    before = changes.look_at_git(tmp_path).entries  # no git yet
    git(tmp_path, "init", "-q")
    opened = []
    monkeypatch.setattr(changes, "_own_file", lambda *a, **k: opened.append(a) or "x")
    found = changes.look_at_git(tmp_path, before)
    assert changes.git_differing(before, found.entries) == ["where"] and opened == []
    assert set(found.entries) == {"where"}


def test_a_git_folder_outside_the_project_is_hashed_without_following_a_link(git_repo, tmp_path_factory):
    tree = tmp_path_factory.mktemp("wt") / "tree"
    git(git_repo, "worktree", "add", "-q", str(tree), "-b", "side")
    found = changes.look_at_git(tree)
    assert found.git and found.complete and set(found.entries) == LABELS
    assert changes.git_differing(found.entries, changes.look_at_git(tree).entries) == []
    put(git_repo, ".git/hooks/pre-commit", "#!/bin/sh\n")  # the shared folder, outside the worktree
    assert changes.git_differing(found.entries, changes.look_at_git(tree).entries) == ["settings"]
    assert str(git_repo) not in json.dumps(changes.look_at_git(tree).as_record())


def test_a_link_in_gits_own_files_makes_the_look_incomplete(git_repo, tmp_path_factory):
    outside = put(tmp_path_factory.mktemp("outside"), "exclude", MARKER)
    (git_repo / ".git" / "info" / "exclude").unlink()
    (git_repo / ".git" / "info" / "exclude").symlink_to(outside)
    found = changes.look_at_git(git_repo)
    assert not found.complete and found.problem == "git-link"


def test_the_hooks_folder_cap_makes_the_look_incomplete(git_repo, monkeypatch):
    monkeypatch.setattr(changes, "GIT_MAX_ENTRIES", 3)
    found = changes.look_at_git(git_repo)  # a new repository's sample hooks are more than three
    assert not found.complete and found.problem == "git-size"


def test_a_git_error_in_the_state_look_is_noted_without_gits_text(git_repo, monkeypatch):
    real = gitops.run

    def run(root, *args):
        if args[0] == "ls-files":
            raise GitError("fatal: %s" % MARKER)
        return real(root, *args)

    monkeypatch.setattr(gitops, "run", run)
    found = changes.look_at_git(git_repo)
    assert found.problem == "git-error" and MARKER not in json.dumps(found.as_record())


def test_git_differing_reports_labels_in_one_fixed_order():
    before = dict.fromkeys(LABELS, "a")
    assert changes.git_differing(before, dict.fromkeys(LABELS, "b")) == [
        "where", "settings", "index-flags", "head", "refs", "staging"]
    assert changes.git_kinds(["staging", "index-flags", "refs", "head"]) == [
        "git's own settings", "commits and branches", "staging"]
    assert changes.acceptable(["head", "refs", "staging"]) and not changes.acceptable(["staging", "index-flags"])
    assert not changes.acceptable(["where"]) and not changes.acceptable(["settings"])


# --- risky kinds of change ---

@pytest.mark.parametrize("path, kind", [
    (".claude/settings.json", "agent-settings"), ("CLAUDE.md", "agent-settings"), (".mcp.json", "agent-settings"),
    (".github/workflows/ci.yml", "ci"), (".gitlab-ci.yml", "ci"), (".circleci/config.yml", "ci"),
    ("Jenkinsfile", "ci"),
    (".husky/pre-commit", "hooks"), (".pre-commit-config.yaml", "hooks"), ("lefthook.yml", "hooks"),
    (".gitattributes", "git-files"), ("sub/.gitignore", "git-files"), (".gitmodules", "git-files"),
    ("package.json", "manifests"), ("requirements-dev.txt", "manifests"), ("pyproject.toml", "manifests"),
    ("Cargo.lock", "manifests"), ("thing.gemspec", "manifests"), ("go.mod", "manifests"),
])
def test_each_kind_of_risky_change_is_named(path, kind):
    assert changes.categorise([path]) == {kind: 1}
    assert changes.categorise([path.upper()]) == {kind: 1}  # a file system may not tell the spellings apart


def test_a_manifest_is_named_wherever_it_is_in_the_tree():
    assert changes.categorise(["services/api/package.json", "tools/x/pyproject.toml"]) == {"manifests": 2}
    assert changes.categorise(["docs/.github/workflows/x.yml", "src/CLAUDE.md"]) == {}  # top of the project only


def test_a_path_in_no_category_is_not_counted():
    assert changes.categorise(["src/app.py", "README.md", "docs/package.json.md"]) == {}
    assert [kind for kind, _, _ in changes.CATEGORIES] == ["agent-settings", "ci", "hooks", "git-files", "manifests"]
    assert changes.risky_said({"manifests": 2, "ci": 1}) == "CI files (1); dependency files (2)"
