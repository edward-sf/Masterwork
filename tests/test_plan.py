"""The production plan and the shipped formats: what `mw` reads, and what it refuses."""
from __future__ import annotations

import os

import pytest

from masterwork import GuardError, MasterworkError, package, plan, project

SLUG = "export-csv"
MARKER = "zzmarkerzz"


def write_plan(root, text, slug=SLUG):
    f = package.dir_for(root, slug) / "production-plan.md"
    f.write_text(text, encoding="utf-8")
    return f


def plan_text(tasks, extra="", version=1):
    lines = ["---", "schema_version: %s" % version]
    if extra:
        lines.append(extra)
    lines.append("tasks:")
    for task_id, fmt, deps in tasks:
        lines += ["  - id: %s" % task_id, "    format: %s" % fmt, "    depends_on: [%s]" % ", ".join(deps)]
    return "\n".join(lines) + "\n---\n# Production plan\n\nProse that mw never reads. %s\n" % MARKER


TWO = [("store", "standard", []), ("api", "standard", ["store"])]


def problems(root, text):
    write_plan(root, text)
    with pytest.raises(GuardError) as exc:
        plan.load(root, SLUG)
    return str(exc.value)


# --- reading files safely ---

def test_read_bounded_returns_the_bytes_of_a_real_file(tmp_path):
    f = tmp_path / "a.md"
    f.write_bytes(b"hello\r\n")
    assert project.read_bounded(tmp_path, f) == b"hello\r\n"


def _reason(root, path):
    with pytest.raises(project.Unreadable) as exc:
        project.read_bounded(root, path)
    return exc.value.reason


def test_read_bounded_says_a_missing_file_is_missing(tmp_path):
    assert _reason(tmp_path, tmp_path / "gone" / "a.md") == "missing"


@pytest.mark.parametrize("where", ["file", "folder", "dangling"])
def test_read_bounded_refuses_a_link_anywhere_on_the_path(tmp_path, tmp_path_factory, where):
    outside = tmp_path_factory.mktemp("outside")
    (outside / "a.md").write_text("secret")
    if where == "file":
        (tmp_path / "d").mkdir()
        (tmp_path / "d" / "a.md").symlink_to(outside / "a.md")
    elif where == "folder":
        (tmp_path / "d").symlink_to(outside, target_is_directory=True)
    else:
        (tmp_path / "d").mkdir()
        (tmp_path / "d" / "a.md").symlink_to(outside / "nothing-here")
    assert _reason(tmp_path, tmp_path / "d" / "a.md") == "link"


def test_read_bounded_refuses_a_fifo_without_opening_it(tmp_path):
    os.mkfifo(str(tmp_path / "a.md"))
    assert _reason(tmp_path, tmp_path / "a.md") == "not-regular"  # opening a FIFO to read would block forever


def test_read_bounded_refuses_a_folder(tmp_path):
    (tmp_path / "a.md").mkdir()
    assert _reason(tmp_path, tmp_path / "a.md") == "not-regular"


def test_read_bounded_allows_256_kib_and_refuses_one_byte_more(tmp_path):
    f = tmp_path / "a.md"
    f.write_bytes(b"a" * project.MAX_READ)
    assert len(project.read_bounded(tmp_path, f)) == 256 * 1024
    f.write_bytes(b"a" * (project.MAX_READ + 1))
    assert _reason(tmp_path, f) == "too-large"


def test_read_bounded_never_reads_past_the_cap_when_a_file_grows(tmp_path, monkeypatch):
    f = tmp_path / "a.md"
    f.write_bytes(b"a" * (project.MAX_READ + 5000))
    real = os.lstat

    def small(path, *args, **kwargs):  # the size check sees a small file; the read must still stop at the cap
        st = real(path, *args, **kwargs)
        return os.stat_result((st.st_mode, st.st_ino, st.st_dev, st.st_nlink, st.st_uid, st.st_gid, 10,
                               st.st_atime, st.st_mtime, st.st_ctime))

    monkeypatch.setattr(project.os, "lstat", small)
    assert _reason(tmp_path, f) == "too-large"


def test_read_bounded_refuses_text_that_is_not_utf8(tmp_path):
    f = tmp_path / "a.md"
    f.write_bytes(b"\xff\xfe\x00bad")
    assert _reason(tmp_path, f) == "not-utf8"


# --- the shipped formats ---

def test_every_shipped_format_file_is_valid():
    names = sorted(f.stem for f in project.FORMATS.glob("*.yaml"))
    assert names == ["closing", "standard"]
    for name in names:
        assert plan.load_format(name).id == name


def test_the_standard_format_is_build_test_review_with_checks_going_back_to_build():
    stages = plan.load_format("standard").stages
    assert [(s.id, s.kind, s.on_fail) for s in stages] == [
        ("build", "work", None), ("test", "check", "build"), ("review", "check", "build")]


def test_the_closing_sequence_is_a_review_then_a_human_gate_and_both_reopen():
    stages = plan.load_format("closing").stages
    assert [(s.id, s.kind, s.on_fail) for s in stages] == [
        ("package-review", "check", "reopen"), ("human-approval", "gate", "reopen")]


def test_task_formats_leave_out_the_closing_sequence():
    assert plan.task_formats() == ["standard"]


FORMAT_HEAD = "schema_version: 1\nid: odd\nstages:\n"


@pytest.mark.parametrize("body", [
    "  - id: build\n    kind: work\n    on_fail: build\n",                      # work cannot fail
    "  - id: test\n    kind: check\n",                                           # a check needs on_fail
    "  - id: test\n    kind: check\n    on_fail: test\n",                        # cannot loop to itself
    "  - id: test\n    kind: check\n    on_fail: build\n  - id: build\n    kind: work\n",  # cannot loop forward
    "  - id: build\n    kind: work\n  - id: test\n    kind: check\n    on_fail: reopen\n",  # reopen is closing's
    "  - id: build\n    kind: magic\n",
    "  - id: build\n    kind: work\n  - id: build\n    kind: work\n",
    "  - id: Not_A_Slug\n    kind: work\n",
    "  - id: done\n    kind: work\n",                                            # the record uses this word
    "  - id: waiting\n    kind: work\n",
    "",
])
def test_a_damaged_format_file_is_an_error_not_a_refusal(tmp_path, monkeypatch, body):
    (tmp_path / "odd.yaml").write_text(FORMAT_HEAD + body + ("#%s\n" % MARKER))
    monkeypatch.setattr(project, "FORMATS", tmp_path)
    with pytest.raises(MasterworkError) as exc:
        plan.load_format("odd")
    assert not isinstance(exc.value, GuardError)
    assert str(exc.value).startswith("formats/odd.yaml is not valid: ")
    assert "reinstall or update the plugin" in str(exc.value) and MARKER not in str(exc.value)


def test_a_format_whose_id_does_not_match_its_file_name_is_damaged(tmp_path, monkeypatch):
    (tmp_path / "other.yaml").write_text(FORMAT_HEAD + "  - id: build\n    kind: work\n")
    monkeypatch.setattr(project, "FORMATS", tmp_path)
    with pytest.raises(MasterworkError, match="formats/other.yaml is not valid"):
        plan.load_format("other")


# --- the plan ---

def test_a_package_with_no_plan_has_none(feature_pkg):
    assert plan.load(feature_pkg, SLUG) is None and plan.sha256(feature_pkg, SLUG) is None


def test_a_valid_plan_gives_its_tasks_in_order(feature_pkg):
    write_plan(feature_pkg, plan_text(TWO))
    tasks = plan.load(feature_pkg, SLUG).tasks
    assert [(t.id, t.format, t.depends_on) for t in tasks] == [("store", "standard", []), ("api", "standard", ["store"])]


def test_depends_on_may_be_left_out(feature_pkg):
    write_plan(feature_pkg, "---\nschema_version: 1\ntasks:\n  - id: only\n    format: standard\n---\n")
    assert plan.load(feature_pkg, SLUG).tasks[0].depends_on == []


def test_the_plan_hash_follows_the_whole_file(feature_pkg):
    f = write_plan(feature_pkg, plan_text(TWO))
    first = plan.sha256(feature_pkg, SLUG)
    f.write_text(f.read_text() + "one more line of prose\n")
    assert len(first) == 64 and plan.sha256(feature_pkg, SLUG) != first


def test_every_problem_is_listed_at_once_one_per_line(feature_pkg):
    msg = problems(feature_pkg, plan_text([("store", "standard", ["api"]), ("api", "nope", ["api"]),
                                           ("store", "standard", [])], extra="owner: someone"))
    first, *rest = msg.split("\n")
    assert first == ("production-plan.md cannot be used yet. Fix these 5 problems in "
                     ".masterwork/packages/export-csv/production-plan.md, then run the command again:")
    assert rest == [
        "  - the plan has a key at the top that mw does not use; only schema_version and tasks are allowed",
        "  - task store depends on api, which is not listed before it; list api earlier in the plan",
        "  - task api: its format is not one that is available; the formats available are standard",
        "  - task api depends on itself",
        "  - task store appears more than once; ids must be unique",
    ]


def test_one_problem_reads_in_the_singular(feature_pkg):
    msg = problems(feature_pkg, plan_text([("store", "standard", [])], version=2))
    assert msg.split("\n") == [
        "production-plan.md cannot be used yet. Fix this problem in "
        ".masterwork/packages/export-csv/production-plan.md, then run the command again:",
        "  - schema_version must be 1"]


@pytest.mark.parametrize("text, problem", [
    ("# no header\n", "the first line of the file is not a header; the plan must start with a --- header"),
    ("---\nschema_version: true\ntasks:\n  - id: a\n    format: standard\n---\n", "schema_version must be 1"),
    ("---\nschema_version: 1\ntasks: []\n---\n", "tasks is empty; list at least one task"),
    ("---\nschema_version: 1\n---\n", "tasks is empty; list at least one task"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    title: %s\n---\n" % MARKER,
     "task 1 has a key that mw does not use; only id, format and depends_on are allowed"),
    ("---\nschema_version: 1\ntasks:\n  - format: standard\n---\n", "task 1 has no id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n---\n", "task 1 has no format"),
    ("---\nschema_version: 1\ntasks:\n  - id: Bad_%s\n    format: standard\n---\n" % MARKER,
     "task 1: the id must be lowercase letters, digits and hyphens, up to 49 characters, starting with a "
     "letter or digit"),
    ("---\nschema_version: 1\ntasks:\n  - id: package\n    format: standard\n---\n",
     "the id package is reserved for the final checks; give task 1 another id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: closing\n---\n",
     "task a: its format is not one that is available; the formats available are standard"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n  - id: b\n    format: standard\n"
     "    depends_on: [a, a]\n---\n", "task b lists the same dependency more than once"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: [%s]\n---\n" % MARKER,
     "task a depends on something that is not a task id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: later\n---\n",
     "task a depends on something that is not a task id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: [b]\n  - id: b\n"
     "    format: standard\n---\n", "task a depends on b, which is not listed before it; list b earlier in the plan"),
])
def test_each_plan_problem_is_named_without_repeating_the_plan(feature_pkg, text, problem):
    msg = problems(feature_pkg, text)
    assert msg.split("\n")[1:] == ["  - " + problem]
    assert MARKER not in msg


def test_a_cycle_cannot_be_written(feature_pkg):
    msg = problems(feature_pkg, plan_text([("a", "standard", ["b"]), ("b", "standard", ["a"])]))
    assert "task a depends on b, which is not listed before it" in msg


def test_a_header_that_cannot_be_parsed_is_an_error_naming_only_the_line(feature_pkg):
    write_plan(feature_pkg, "---\nschema_version: 1\ntasks: {%s: 1}\n---\n" % MARKER)
    with pytest.raises(MasterworkError) as exc:
        plan.load(feature_pkg, SLUG)
    assert not isinstance(exc.value, GuardError)
    assert str(exc.value) == (".masterwork/packages/export-csv/production-plan.md: line 3 could not be read. "
                              "Fix that line, then run the command again.")


def test_a_plan_that_is_not_utf8_is_an_error(feature_pkg):
    (package.dir_for(feature_pkg, SLUG) / "production-plan.md").write_bytes(b"---\n\xff\xfe\n---\n")
    with pytest.raises(MasterworkError) as exc:
        plan.load(feature_pkg, SLUG)
    assert not isinstance(exc.value, GuardError)
    assert str(exc.value) == (".masterwork/packages/export-csv/production-plan.md is not valid UTF-8 text. "
                              "Save it as plain text, then run the command again.")


def test_a_plan_behind_a_link_is_refused_and_never_read(feature_pkg, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "plan.md"
    outside.write_text(plan_text(TWO))
    (package.dir_for(feature_pkg, SLUG) / "production-plan.md").symlink_to(outside)
    for call in (plan.load, plan.sha256):
        with pytest.raises(GuardError, match=r"^\.masterwork/packages/export-csv/production-plan\.md is a symbolic "
                                             r"link, or sits under one, or leads outside the project"):
            call(feature_pkg, SLUG)


def test_a_formats_folder_in_the_project_or_the_package_is_ignored(feature_pkg):
    planted = "schema_version: 1\nid: easy\nstages:\n  - id: build\n    kind: work\n"
    for folder in (feature_pkg / "formats", package.dir_for(feature_pkg, SLUG) / "formats",
                   feature_pkg / ".masterwork" / "formats", feature_pkg / "masterwork" / "formats"):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "easy.yaml").write_text(planted)
    assert "task a: its format is not one that is available" in problems(
        feature_pkg, plan_text([("a", "easy", [])]))
    assert plan.task_formats() == ["standard"]
