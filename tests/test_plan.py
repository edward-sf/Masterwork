"""The production plan and the shipped formats: what `mw` reads, and what it refuses."""
from __future__ import annotations

import os

import time
from pathlib import Path

import pytest

from conftest import card, cards, run_mw
from masterwork import GuardError, MasterworkError, package, plan, project, refs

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
    ids = list(dict.fromkeys(t for t, _, _ in tasks if plan.is_id(t) and t != plan.CLOSING_TASK))
    return ("\n".join(lines) + "\n---\n# Production plan\n\nProse before the first card. %s\n\n" % MARKER
            + cards(*ids))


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


def test_the_closing_sequence_reviews_integrates_screens_then_asks_the_person():
    stages = plan.load_format("closing").stages
    assert [(s.id, s.kind, s.on_fail) for s in stages] == [
        ("package-review", "check", "reopen"), ("integration", "work", None), ("security-screen", "work", None),
        ("security-review", "check", "reopen"), ("privacy-review", "check", "reopen"),
        ("human-approval", "gate", "reopen")]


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
    write_plan(feature_pkg, "---\nschema_version: 1\ntasks:\n  - id: only\n    format: standard\n---\n"
               + cards("only"))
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


A, AB = cards("a"), cards("a", "b")


@pytest.mark.parametrize("text, problem", [
    ("# no header\n", "the first line of the file is not a header; the plan must start with a --- header"),
    ("---\nschema_version: true\ntasks:\n  - id: a\n    format: standard\n---\n" + A, "schema_version must be 1"),
    ("---\nschema_version: 1\ntasks: []\n---\n", "tasks is empty; list at least one task"),
    ("---\nschema_version: 1\n---\n", "tasks is empty; list at least one task"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    title: %s\n---\n" % MARKER + A,
     "task 1 has a key that mw does not use; only id, format and depends_on are allowed"),
    ("---\nschema_version: 1\ntasks:\n  - format: standard\n---\n", "task 1 has no id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n---\n" + A, "task 1 has no format"),
    ("---\nschema_version: 1\ntasks:\n  - id: Bad_%s\n    format: standard\n---\n" % MARKER,
     "task 1: the id must be lowercase letters, digits and hyphens, up to 49 characters, starting with a "
     "letter or digit"),
    ("---\nschema_version: 1\ntasks:\n  - id: package\n    format: standard\n---\n",
     "the id package is reserved for the final checks; give task 1 another id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: closing\n---\n" + A,
     "task a: its format is not one that is available; the formats available are standard"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n  - id: b\n    format: standard\n"
     "    depends_on: [a, a]\n---\n" + AB, "task b lists the same dependency more than once"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: [%s]\n---\n" % MARKER + A,
     "task a depends on something that is not a task id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: later\n---\n" + A,
     "task a depends on something that is not a task id"),
    ("---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n    depends_on: [b]\n  - id: b\n"
     "    format: standard\n---\n" + AB,
     "task a depends on b, which is not listed before it; list b earlier in the plan"),
])
def test_each_plan_problem_is_named_without_repeating_the_plan(feature_pkg, text, problem):
    msg = problems(feature_pkg, text)
    assert msg.split("\n")[1:] == ["  - " + problem]
    assert MARKER not in msg


def test_a_cycle_cannot_be_written(feature_pkg):
    msg = problems(feature_pkg, plan_text([("a", "standard", ["b"]), ("b", "standard", ["a"])]))
    assert "task a depends on b, which is not listed before it" in msg


def test_a_header_that_cannot_be_parsed_is_refused_naming_only_the_line(feature_pkg):
    """The person or the Planner wrote the plan and can fix it, so a header that cannot be read is a refusal
    (exit 2) like every other plan problem, and only its line number is named, never the parser's text."""
    write_plan(feature_pkg, "---\nschema_version: 1\ntasks: {%s: 1}\n---\n" % MARKER)
    with pytest.raises(GuardError) as exc:
        plan.load(feature_pkg, SLUG)
    assert str(exc.value) == (".masterwork/packages/export-csv/production-plan.md: line 3 of the header could not be "
                              "read. Fix that line, then run the command again.")
    assert plan.examine(feature_pkg, SLUG).problems == ["line 3 of the header could not be read; fix that line"]


def test_a_plan_that_is_not_utf8_is_refused(feature_pkg):
    (package.dir_for(feature_pkg, SLUG) / "production-plan.md").write_bytes(b"---\n\xff\xfe\n---\n")
    for call in (plan.load, plan.sha256):
        with pytest.raises(GuardError) as exc:
            call(feature_pkg, SLUG)
        assert str(exc.value) == (".masterwork/packages/export-csv/production-plan.md is not valid UTF-8 text. "
                                  "Save it as plain text, then run the command again.")
    code, out = run_mw(feature_pkg, "screening", "plan-read", SLUG, "clear", "read")
    assert (code, out) == (2, "refused: .masterwork/packages/export-csv/production-plan.md is not valid UTF-8 text. "
                              "Save it as plain text, then run the command again.\n")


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


# --- the plan's body: one card for each task ---

HEAD = "---\nschema_version: 1\ntasks:\n  - id: store\n    format: standard\n---\n"   # six lines: the body starts at 7
HEAD_TWO = HEAD.replace("---\n", "---\n", 1)[:-4] + "  - id: api\n    format: standard\n---\n"  # eight lines
CARD = card("store", needs=("`package:spec.md`",), task="Build it.", done="- Tests pass.")
# line 7 "## store", 9 "### Task", 10 its text, 12 "### Needs", 13 its item, 15 "### Touches", 16 its item,
# 18 "### Done when", 19 its text
L4 = ("line %d: %s: a ## heading must be the id of a task, a ### heading must be Task, Needs, Touches or Done when "
      "inside a card, and before the first card only a # title and plain text are allowed; change it or remove it")
L10 = ("task store, line %d: under %s every line must be one list item that starts with \"- \" and fits on one "
       "line; this one is not")
L11 = ("task store: item %d under Needs: %s: a Needs item must start with a reference in backticks to the spec, a "
       "project document, a decision record or a Role's file; write it as package:spec.md#<section>, "
       "canon:<FILE>#<section>, canon:decisions/<NNNN> or package:<role-id>/<path>; a section is lowercase "
       "letters, digits and hyphens, and a Role's file takes no section")
L12 = ("task store: item %d under Needs points at the plan itself, the decision log, the decision and document "
       "drafts, the package record or a plan that was set aside, which a card may not cite; cite the spec or a document instead")
L13 = ("task store: item %d under Needs names a section that spec.md does not have; use the name of a ## heading "
       "in spec.md, in lowercase with hyphens")
L14 = ("task store: Needs lists nothing from the spec; add package:spec.md or package:spec.md#<section>, so the "
       "task can be traced to what was agreed")
L15 = ("task store: item %d under Touches: %s: a Touches item must start with a path inside the project, in "
       "backticks; write it from the project's top folder, with no ~, .., colon, wildcard or backslash, no part "
       "ending in a dot or a space, and no space just inside the backticks")
L16 = ("task store: item %d under Touches is inside .masterwork/, masterwork/ or .git/, in any capitals; a task may "
       "not change those, so name the project's own files instead")
L17 = "line %d: this line has a character that does not print (U+%04X); remove it"
L18 = ("line %d: %s: this line has markup a reader would not see (an HTML tag or comment, a link, an image, a link "
       "definition or a character reference); show such text only inside a fenced block, or remove it")
L19 = ("line %d: %s: this line would be read as something other than it looks (a heading underline, a block quote, "
       "three or more backticks or tildes where no fence starts, or a # straight after a list marker); reword it "
       "as plain text")
L21 = ("line %d: text after a fence marker: a line that opens a fenced block may hold at most one plain word after "
       "the backticks or tildes; remove the rest")


def found(root, body, head=HEAD):
    """The problems `mw` lists for a plan with this body, without the list marker."""
    lines = problems(root, head + body).split("\n")[1:]
    assert all(line.startswith("  - ") for line in lines), lines
    return [line[4:] for line in lines]


def loads(root, body, head=HEAD):
    write_plan(root, head + body)
    return plan.load(root, SLUG)


def test_a_plan_with_one_card_per_task_loads(feature_pkg):
    write_plan(feature_pkg, plan_text(TWO))
    loaded = plan.load(feature_pkg, SLUG)
    assert list(loaded.cards) == ["store", "api"]
    assert loaded.cards["api"].needs == [refs.Ref("package", "spec.md")]
    assert loaded.cards["api"].touches == ["src/app.py"]
    assert plan.problems(feature_pkg, SLUG) == []


def test_a_card_is_the_section_its_task_id_names(feature_pkg):
    loaded = loads(feature_pkg, "# A title\n\nAn overview in plain text.\n\n" + CARD)
    assert loaded.cards["store"].task == "store" and refs.section_id("store") == "store"


def test_each_form_a_card_may_cite_or_touch_loads(feature_pkg):
    loaded = loads(feature_pkg, card("store", needs=(
        "`package:spec.md#scope` the rules", "`package:technical-architect/design.md` the design",
        "`canon:ARCHITECTURE.md`", "`canon:ARCHITECTURE.md#interfaces` the plan's body", "`canon:decisions/0015`"),
        touches=("`src/app.py` the entry point", "`tests/`", "`docs/my notes.md`")))
    assert [str(r) for r in loaded.cards["store"].needs] == [
        "package:spec.md#scope", "package:technical-architect/design.md", "canon:ARCHITECTURE.md",
        "canon:ARCHITECTURE.md#interfaces", "canon:decisions/0015"]
    assert loaded.cards["store"].touches == ["src/app.py", "tests/", "docs/my notes.md"]


def test_a_card_may_cite_the_privacy_engineers_review(feature_pkg):
    loaded = loads(feature_pkg, card("store", needs=("`package:spec.md` what was agreed",
                                                     "`package:privacy-engineer/review.md` the requirements")))
    assert [str(r) for r in loaded.cards["store"].needs] == ["package:spec.md", "package:privacy-engineer/review.md"]
    assert "integrator" not in plan._citable_roles() and "spec-reviewer" not in plan._citable_roles()


def test_a_task_without_a_card_is_refused(feature_pkg):
    assert found(feature_pkg, "# Title\n\nOnly prose.\n") == [
        'task store has no card; add a section headed "## store" for it']


def test_a_task_with_two_cards_is_refused(feature_pkg):
    assert found(feature_pkg, CARD + "\n" + CARD) == [
        "task store has more than one card (the extra one starts at line 21); keep one"]


def test_a_card_for_an_unknown_task_is_refused(feature_pkg):
    assert found(feature_pkg, CARD + "\n## other\n\n### Task\nText.\n") == [L4 % (21, "heading is not a task id")]


def test_cards_out_of_plan_order_are_refused(feature_pkg):
    assert HEAD_TWO.count("\n") == 8
    assert found(feature_pkg, cards("api", "store"), HEAD_TWO) == [
        "task store: its card (line 23) is out of order; put the cards in the same order as the tasks in the plan"]


def test_a_level_3_heading_before_the_first_card_is_refused(feature_pkg):
    assert found(feature_pkg, "### Task\n\nText.\n\n" + CARD) == [L4 % (7, "heading before the first card")]


def test_a_level_2_heading_before_the_first_card_is_refused(feature_pkg):
    assert found(feature_pkg, "## Overview\n\nText.\n\n" + CARD) == [L4 % (7, "heading is not a task id")]


def test_a_level_1_heading_after_the_first_card_is_refused(feature_pkg):
    assert loads(feature_pkg, "# Title\n\n" + CARD) is not None
    assert found(feature_pkg, CARD + "\n# Another title\n\nMore text.\n") == [
        L4 % (21, "# heading after the first card")]


@pytest.mark.parametrize("body, problem", [
    (CARD.replace("### Needs\n- `package:spec.md`\n\n", ""),
     'task store has no Needs part; add a "### Needs" heading to its card'),
    (CARD.replace("### Done when\n- Tests pass.\n", ""),
     'task store has no Done when part; add a "### Done when" heading to its card'),
    (CARD + "\n### Task\nAgain.\n",
     "task store: the parts must be Task, Needs, Touches and Done when, each once and in that order; the problem "
     "is at line 21"),
    (CARD.replace("### Needs\n- `package:spec.md`\n\n### Touches\n- `src/app.py`\n",
                  "### Touches\n- `src/app.py`\n\n### Needs\n- `package:spec.md`\n"),
     "task store: the parts must be Task, Needs, Touches and Done when, each once and in that order; the problem "
     "is at line 15"),
    (CARD + "\n### Notes\nMore.\n", L4 % (21, "heading is not a part")),
    (CARD.replace("### Task", "### task"), L4 % (9, "heading is not a part")),
])
def test_a_card_needs_its_four_parts_once_each_in_order(feature_pkg, body, problem):
    assert problem in found(feature_pkg, body)
    assert len(found(feature_pkg, body)) == (2 if "### task" in body else 1)  # a miswritten label is also missing


def test_the_first_and_last_parts_need_text(feature_pkg):
    assert found(feature_pkg, CARD.replace("Build it.\n", "")) == ["task store: the Task part has no text; write it"]
    assert found(feature_pkg, CARD.replace("- Tests pass.\n", "\n\n")) == [
        "task store: the Done when part has no text; write it"]


def test_the_list_parts_need_an_item(feature_pkg):
    assert found(feature_pkg, CARD.replace("- `package:spec.md`\n", "")) == [
        'task store: the Needs part has no items; list at least one, each starting with "- "']
    assert found(feature_pkg, CARD.replace("- `src/app.py`\n", "")) == [
        'task store: the Touches part has no items; list at least one, each starting with "- "']


def test_text_between_a_card_heading_and_its_first_part_is_refused(feature_pkg):
    assert found(feature_pkg, CARD.replace("## store\n", "## store\nRead this first.\nAnd this.\n")) == [
        "task store, line 8: only blank lines may come between a card's heading and its first part; start the "
        'card with "### Task"']


@pytest.mark.parametrize("extra", ["The spec says why.", "  wrapped onto a second line", "    - a nested item",
                                   "#### A deeper heading", "+ another marker"])
def test_a_list_part_holds_only_one_line_list_items(feature_pkg, extra):
    assert found(feature_pkg, CARD.replace("- `package:spec.md`\n", "- `package:spec.md`\n%s\n" % extra)) == [
        L10 % (14, "Needs")]
    assert found(feature_pkg, CARD.replace("- `src/app.py`\n", "- `src/app.py`\n%s\n" % extra)) == [
        L10 % (17, "Touches")]


def test_a_card_with_no_spec_reference_is_refused(feature_pkg):
    assert found(feature_pkg, CARD.replace("`package:spec.md`", "`canon:ARCHITECTURE.md#interfaces`")) == [L14]


SPEC = "# Spec\n\n## Who it's for\n\nText.\n\n```\n## Fenced\n```\n\n   ## Scope\n\n### Deeper\n"


def test_a_spec_section_that_does_not_exist_is_refused(feature_pkg):
    (package.dir_for(feature_pkg, SLUG) / "spec.md").write_text(SPEC)
    for section in ("nope", "fenced", "deeper", "Scope", "who it's for", ""):
        assert found(feature_pkg, CARD.replace("`package:spec.md`", "`package:spec.md#%s`" % section)) == [L13 % 1]


def test_an_existing_spec_section_loads(feature_pkg):
    (package.dir_for(feature_pkg, SLUG) / "spec.md").write_text(SPEC)
    for section in ("who-its-for", "scope"):
        assert loads(feature_pkg, CARD.replace("`package:spec.md`", "`package:spec.md#%s`" % section))


@pytest.mark.parametrize("heading, name", [
    ("Who it's for", "who-its-for"), ("Voice and copy", "voice-and-copy"), ("Out of scope", "out-of-scope"),
    ("  Data & state  ", "data--state"), ("R2-D2 (v1.0)", "r2-d2-v10"), ("\u0130stanbul Gr\u00f6\u00dfe", "stanbul-gre"),
])
def test_section_names_follow_the_renderer_rule(heading, name):
    assert refs.section_id(heading) == name


@pytest.mark.parametrize("item, problem", [
    ("`package:production-plan.md`", L12 % 2),
    ("`package:production-plan.md#store`", L12 % 2),
    ("`package:decision-log.md`", L12 % 2),
    ("`package:adrs/0001-a-decision.md`", L12 % 2),
    ("`package:package.md`", L12 % 2),
    ("`package:canon/SECURITY.md`", L12 % 2),
    ("`package:production-planner/set-aside-plan-1.md`", L12 % 2),
    ("`brief:B-0001`", L11 % (2, "unknown kind of reference")),
    ("`web:example`", L11 % (2, "unknown kind of reference")),
    ("the spec, in words", L11 % (2, "not a reference")),
    ("`package:spec.md", L11 % (2, "not a reference")),
    ("``", L11 % (2, "not a reference")),
    ("`spec.md`", L11 % (2, "not a reference")),
    ("`package:technical-architect/../spec.md`", L11 % (2, "bad path part")),
    ("`package:technical-architect//design.md`", L11 % (2, "bad path part")),
    ("`package:technical-architect/./design.md`", L11 % (2, "bad path part")),
    ("`package:technical-architect/a\\b.md`", L11 % (2, "bad path part")),
    ("`package:technical-architect/`", L11 % (2, "bad path part")),
    ("`package:technical-architect/design.md#interfaces`", L11 % (2, "not a reference")),
    ("`canon:SECURITY.md#Threats`", L11 % (2, "not a reference")),
    ("`package:workshop-facilitator/notes.md`", L11 % (2, "unknown Role")),
    ("`package:ghost/notes.md`", L11 % (2, "unknown Role")),
    ("`package:notes.md`", L11 % (2, "unknown Role")),
    ("`canon:OTHER.md`", L11 % (2, "not a reference")),
    ("`canon:index.md`", L11 % (2, "not a reference")),
    ("`canon:SECURITY.md#Not A Section`", L11 % (2, "not a reference")),
    ("`canon:SECURITY.md#`", L11 % (2, "not a reference")),
    ("`canon:decisions/12`", L11 % (2, "bad decision number")),
    ("`canon:decisions/0012-title`", L11 % (2, "bad decision number")),
    ("`canon:decisions/0012#why`", L11 % (2, "bad decision number")),
])
def test_each_needs_form_that_is_not_allowed_is_refused(feature_pkg, item, problem):
    assert found(feature_pkg, CARD.replace("- `package:spec.md`\n", "- `package:spec.md`\n- %s\n" % item)) == [
        problem]


@pytest.mark.parametrize("item, problem", [
    ("`/etc/hosts`", L15 % (2, "not a project path")),
    ("src/app.py", L15 % (2, "not a project path")),
    ("``", L15 % (2, "not a project path")),
    ("`src/app.py", L15 % (2, "not a project path")),
    ("`~/notes.md`", L15 % (2, "character not allowed")),
    ("`src\\app.py`", L15 % (2, "character not allowed")),
    ("`C:/x`", L15 % (2, "character not allowed")),
    ("`src/*.py`", L15 % (2, "character not allowed")),
    ("`src/a?.py`", L15 % (2, "character not allowed")),
    ("`src/[ab].py`", L15 % (2, "character not allowed")),
    ("`../outside.py`", L15 % (2, "bad path part")),
    ("`src/./app.py`", L15 % (2, "bad path part")),
    ("`src//app.py`", L15 % (2, "bad path part")),
    ("`src/app.`", L15 % (2, "bad path part")),
    ("`src /app.py`", L15 % (2, "bad path part")),
    ("`.git./config`", L15 % (2, "bad path part")),
    ("`.masterwork/../x`", L15 % (2, "bad path part")),
    ("` src/app.py`", L15 % (2, "space inside the backticks")),
    ("`src/app.py `", L15 % (2, "space inside the backticks")),
    ("`.GIT/config`", L16 % 2),
    ("`.git`", L16 % 2),
    ("`.masterwork/packages/x/spec.md`", L16 % 2),
    ("`Masterwork/canon/SECURITY.md`", L16 % 2),
])
def test_each_touches_form_that_is_not_allowed_is_refused(feature_pkg, item, problem):
    assert found(feature_pkg, CARD.replace("- `src/app.py`\n", "- `src/app.py`\n- %s\n" % item)) == [problem]


@pytest.mark.parametrize("char", ["\u200b", "\u202e", "\U000e0041", "\ufe0f", "\x0b", "\u2028", "\ue000"])
def test_a_character_that_does_not_print_is_refused_by_line_and_code_point(feature_pkg, char):
    msg = problems(feature_pkg, HEAD + CARD.replace("Build it.", "Build%s it." % char))
    assert msg.split("\n")[1:] == ["  - " + L17 % (10, ord(char))]
    assert char not in msg and msg.isascii()


def test_a_character_that_does_not_print_is_refused_in_the_header_too(feature_pkg):
    msg = problems(feature_pkg, HEAD.replace("schema_version: 1", "schema_version: 1\u200b") + CARD)
    assert msg.split("\n")[1:2] == ["  - " + L17 % (2, 0x200B)]


def test_tab_line_feed_and_carriage_return_are_allowed(feature_pkg):
    text = (HEAD + CARD.replace("Build it.", "Build\tit.")).replace("\n", "\r\n")
    write_plan(feature_pkg, text).write_bytes(text.encode("utf-8"))
    assert list(plan.load(feature_pkg, SLUG).cards) == ["store"]


@pytest.mark.parametrize("text, rule", [
    ("<!-- %s -->" % MARKER, "HTML tag or comment"),
    ("<details>", "HTML tag or comment"),
    ("<span hidden>%s</span>" % MARKER, "HTML tag or comment"),
    ("See <https://example.com/%s>." % MARKER, "HTML tag or comment"),
    ("In code: `<!-- %s -->`." % MARKER, "HTML tag or comment"),
    ("[%s]: https://example.com" % MARKER, "link definition"),
    ("   [%s]: https://example.com" % MARKER, "link definition"),
    ("- [%s]: https://example.com" % MARKER, "link definition"),
    ("1. [%s]: https://example.com" % MARKER, "link definition"),
    ("* - [%s]: /somewhere" % MARKER, "link definition"),
    ("      [%s]: /somewhere" % MARKER, "link definition"),
    ("See [the page](https://example.com/%s)." % MARKER, "link or image"),
    ("![%s]" % MARKER, "link or image"),
    ("Hidden &#x202E; here.", "character reference"),
    ("Hidden &#8238; here.", "character reference"),
    ("Hidden &ZeroWidthSpace; here.", "character reference"),
])
def test_hidden_markup_outside_a_fence_is_refused(feature_pkg, text, rule):
    msg = problems(feature_pkg, HEAD + CARD.replace("Build it.", text))
    assert msg.split("\n")[1:] == ["  - " + L18 % (10, rule)]
    assert MARKER not in msg
    before = problems(feature_pkg, HEAD + text + "\n\n" + CARD)  # the same holds before the first card
    assert before.split("\n")[1:] == ["  - " + L18 % (7, rule)]


def test_plain_text_that_only_looks_like_markup_loads(feature_pkg):
    assert loads(feature_pkg, CARD.replace("Build it.", "Keep a < b and x <= y; R&D stays; [see below] and (so on)."))


def test_markup_inside_a_fence_loads(feature_pkg):
    fenced = "Build it.\n\n```html\n<!-- a comment --> [a](b) ![c] &#x202E; &nbsp;\n> quoted\n## store\n===\n```"
    assert list(loads(feature_pkg, CARD.replace("Build it.", fenced)).cards) == ["store"]


@pytest.mark.parametrize("body, expected", [
    # a fence that is never closed runs to the end of the file, so the parts inside it are not parts
    (CARD.replace("Build it.\n", "Build it.\n\n```\n"),
     ['task store has no Needs part; add a "### Needs" heading to its card',
      'task store has no Touches part; add a "### Touches" heading to its card',
      'task store has no Done when part; add a "### Done when" heading to its card']),
    # a fence is closed only by its own character
    (CARD.replace("Build it.\n", "Build it.\n\n```\n~~~\n## other\n```\n"), []),
    (CARD.replace("Build it.\n", "Build it.\n\n~~~~\n~~~\n## other\n~~~~~\n"), []),
    # a heading inside a fence is not a heading
    ("```\n## store\n```\n\n" + CARD, []),
    # a heading may be indented by up to three spaces, and no more
    (CARD.replace("## store", "   ## store"), []),
    ("    ## store\n\nJust text.\n", [L19 % (7, "# after a list marker"),
                                    'task store has no card; add a section headed "## store" for it']),
    # closing #s stay in the heading's text, so it is not the task's id
    ("## store ##\n", [L4 % (7, "heading is not a task id"),
                       'task store has no card; add a section headed "## store" for it']),
    # a reader would see a heading or a code block in each of these, and mw would not
    (CARD.replace("Build it.", "> ## other"), [L19 % (10, "block quote")]),
    (CARD.replace("Build it.", "- > ## other"), [L19 % (10, "block quote")]),
    (CARD.replace("Build it.", "- ```"), [L19 % (10, "backticks or tildes")]),
    (CARD.replace("Build it.", "Use ``` here."), [L19 % (10, "backticks or tildes")]),
    (CARD.replace("Build it.", "```text %s" % MARKER), [L21 % 10]),
    (CARD.replace("Build it.", "~~~ two words"), [L21 % 10]),
    (CARD.replace("Build it.", "``` a`b"), [L19 % (10, "backticks or tildes")]),
    (CARD.replace("Build it.", "- ## other"), [L19 % (10, "# after a list marker")]),
    (CARD.replace("Build it.", "1. # other"), [L19 % (10, "# after a list marker")]),
    (CARD.replace("- Tests pass.", "- #12 is closed"), [L19 % (19, "# after a list marker")]),
    # inside a list item a reader takes a tab or deeper indentation as part of the item, so these are seen too
    (CARD.replace("Build it.", "- one\n\t## other"), [L19 % (11, "# after a list marker")]),
    (CARD.replace("Build it.", "- one\n    ## other"), [L19 % (11, "# after a list marker")]),
    (CARD.replace("Build it.", "- one\n \t# other"), [L19 % (11, "# after a list marker")]),
    (CARD.replace("Build it.", "- one\n\t> ## other"), [L19 % (11, "block quote")]),
    (CARD.replace("Build it.", "- one\n\t- > other"), [L19 % (11, "block quote")]),
    (CARD.replace("Build it.", "- one\n\t```"), [L19 % (11, "backticks or tildes")]),
    (CARD.replace("Build it.", "- one\n      ==="), [L19 % (11, "heading underline")]),
    (CARD.replace("Build it.", "- one\n\t---"), [L19 % (11, "heading underline")]),
    (CARD.replace("Build it.", "- one\n\t[%s]: /somewhere" % MARKER), [L18 % (11, "link definition")]),
    (CARD.replace("Build it.", "- one\n\t- [%s]: /somewhere" % MARKER), [L18 % (11, "link definition")]),
    # in a plan a fence opens only at the very start of a line: indented, a reader may place it inside a list
    # item and end it where mw would not
    (CARD.replace("Build it.", "- one\n  ```\n  <!-- %s -->\n  ```" % MARKER),
     [L19 % (11, "backticks or tildes"), L18 % (12, "HTML tag or comment"), L19 % (13, "backticks or tildes")]),
    (CARD.replace("Build it.", "Build it.\n\n ~~~\ntext\n ~~~"),
     [L19 % (12, "backticks or tildes"), L19 % (14, "backticks or tildes")]),
    (CARD.replace("Build it.", "   ```text two words"), [L19 % (10, "backticks or tildes")]),
    (CARD.replace("Build it.", "- one\n```\n<!-- shown as code -->\n   ```"), []),
    # deep indentation with ordinary text is still ordinary text
    (CARD.replace("Build it.", "- one\n\tand more of it\n      #hashtag, not a heading"), []),
])
def test_headings_and_fences_are_read_as_a_reader_sees_them(feature_pkg, body, expected):
    if expected:
        got = found(feature_pkg, body)
        assert sorted(got) == sorted(expected)
    else:
        assert list(loads(feature_pkg, body).cards) == ["store"]


def test_a_setext_heading_is_refused(feature_pkg):
    for underline in ("===", "---", "-", "  ==", "= "):
        assert found(feature_pkg, CARD.replace("Build it.\n", "Build it.\n%s\n" % underline)) == [
            L19 % (11, "heading underline")]
    assert loads(feature_pkg, CARD.replace("Build it.\n", "Build it.\n\n---\n"))  # a rule after a blank line


def test_no_body_problem_repeats_the_plan(feature_pkg):
    (package.dir_for(feature_pkg, SLUG) / "spec.md").write_text(SPEC)
    body = ("## %s\n\n" % MARKER
            + card("store", needs=("`package:spec.md#%s`" % MARKER, "`package:%s/x.md` %s" % (MARKER, MARKER),
                                   "%s" % MARKER),
                   touches=("`/%s`" % MARKER, "`.git/%s`" % MARKER),
                   task="<!-- %s --> &%s; and \u200b" % (MARKER, MARKER), done="%s\n===" % MARKER)
            + "### %s\n%s\n" % (MARKER, MARKER))
    msg = problems(feature_pkg, HEAD + body)
    assert MARKER not in msg and msg.isascii()
    for rule in ("heading is not a task id", "under Needs names a section", "unknown Role", "not a reference",
                 "not a project path", "under Touches is inside", "HTML tag or comment", "character reference",
                 "U+200B", "heading underline", "heading is not a part"):
        assert rule in msg, rule


def test_at_most_50_problems_are_listed_then_a_count(feature_pkg):
    first, *rest = problems(feature_pkg, HEAD + "<!-- hidden -->\n" * 60 + CARD).split("\n")
    assert first.startswith("production-plan.md cannot be used yet. Fix these 60 problems in ")
    assert len(rest) == 51 and all(line.startswith("  - line ") for line in rest[:50])
    assert rest[50] == "  and 10 more problems, not listed; fix the ones above, then run the command again"
    last = problems(feature_pkg, HEAD + "<!-- hidden -->\n" * 51 + CARD).split("\n")[-1]
    assert last == "  and 1 more problem, not listed; fix the ones above, then run the command again"
    assert len(problems(feature_pkg, HEAD + "<!-- hidden -->\n" * 50 + CARD).split("\n")) == 51


def test_a_hostile_plan_is_checked_in_bounded_time(feature_pkg):
    room = project.MAX_READ - len(HEAD) - len(CARD) - 64
    for run in ("`", "<", "[", "&", "&a", "#", "- ", "=", "> ", "~", "![", "](", "\u200b"):
        for filler in (run * (room // len(run.encode("utf-8"))),
                       "\n".join([run * 40] * (room // (len(run.encode("utf-8")) * 40 + 1)))):
            write_plan(feature_pkg, HEAD + CARD + "\n" + filler + "\n")
            began = time.perf_counter()
            plan.problems(feature_pkg, SLUG)
            assert time.perf_counter() - began < 5


def test_the_spec_is_read_through_read_bounded(feature_pkg, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "spec.md"
    outside.write_text("# Spec\n\n## %s\n\n## Scope\n" % MARKER)
    spec = package.dir_for(feature_pkg, SLUG) / "spec.md"
    spec.unlink()
    spec.symlink_to(outside)
    body = CARD.replace("- `package:spec.md`\n", "- `package:spec.md#scope`\n- `package:spec.md#%s`\n" % MARKER)
    msg = problems(feature_pkg, HEAD + body)
    assert msg.split("\n")[1:] == [
        "  - .masterwork/packages/export-csv/spec.md is a symbolic link, or sits under one, or leads outside the "
        "project, so the spec sections the cards cite cannot be checked; replace it with a real file"]
    assert MARKER not in msg
    assert loads(feature_pkg, CARD)  # a card that cites no section never needs the spec read


def test_a_plan_that_cannot_be_read_is_one_problem_for_status(feature_pkg, tmp_path_factory):
    f = write_plan(feature_pkg, "---\nschema_version: 1\ntasks: {%s: 1}\n---\n" % MARKER)
    assert plan.problems(feature_pkg, SLUG) == ["line 3 of the header could not be read; fix that line"]
    f.write_bytes(b"---\n\xff\xfe\n---\n")
    assert plan.problems(feature_pkg, SLUG) == ["the file is not valid UTF-8 text; save it as plain text"]
    f.write_bytes(b"a" * (project.MAX_READ + 1))
    assert plan.problems(feature_pkg, SLUG) == ["the file is larger than 256 KiB; shorten it"]
    f.unlink()
    assert plan.problems(feature_pkg, SLUG) == []
    f.mkdir()
    assert plan.problems(feature_pkg, SLUG) == ["the file is not a regular file; replace it with a text file"]
    f.rmdir()
    outside = tmp_path_factory.mktemp("outside") / "plan.md"
    outside.write_text(plan_text(TWO))
    f.symlink_to(outside)
    assert plan.problems(feature_pkg, SLUG) == [
        "the file is a symbolic link, or sits under one, or leads outside the project; replace it with a real file"]


# --- the Planner's instructions and the checks agree ---

ROLES = Path(__file__).resolve().parent.parent / "roles"


def _example_plan():
    """The example plan in the Production Planner's Output section."""
    text = (ROLES / "production-planner.md").read_text(encoding="utf-8")
    output = text[text.index("\n## Output\n"):text.index("\n## Done when\n")]
    blocks = [block for block in output.split("\n```\n") if block.startswith("---\nschema_version: 1\n")]
    assert len(blocks) == 1
    return blocks[0] + "\n"


def test_the_planners_example_plan_loads(feature_pkg):
    write_plan(feature_pkg, _example_plan())  # the package's spec is the shipped template, whose sections it cites
    loaded = plan.load(feature_pkg, SLUG)
    assert len(loaded.tasks) >= 2 and list(loaded.cards) == [t.id for t in loaded.tasks]
    assert any(t.depends_on for t in loaded.tasks)
    assert all(card_.needs and card_.touches for card_ in loaded.cards.values())


def test_the_part_labels_match_the_planners_output_section():
    example = _example_plan()
    assert plan.PARTS == ("Task", "Needs", "Touches", "Done when")
    headings = [line[4:] for line in example.splitlines() if line.startswith("### ")]
    assert headings == list(plan.PARTS) * (len(headings) // 4)
    guide = (ROLES / "workshop-facilitator.md").read_text(encoding="utf-8")
    for label in plan.PARTS:
        assert "> > %s: " % label in guide, label
    role = (ROLES / "production-planner.md").read_text(encoding="utf-8")
    for label in plan.PARTS:
        assert "| `### %s` |" % label in role, label


def test_the_planners_example_shows_what_a_readable_card_holds():
    lines = _example_plan().splitlines()
    for number, line in enumerate(lines):
        if line == "### Task":  # an opening sentence in plain words
            assert lines[number + 1][:1].isupper() and lines[number + 1].rstrip().endswith(".")
    needs = False
    for line in lines:
        if line.startswith("### "):
            needs = line == "### Needs"
        elif needs and line.startswith("- "):  # a note in words after every reference
            assert len(line.split("` ", 1)[1].split()) >= 3, line


def test_mw_never_asks_for_input():
    """`mw` prints and exits. A question is put to the person in the conversation, never by a prompt in code."""
    scripts = Path(__file__).resolve().parent.parent / "plugin" / "scripts"
    asking = [f.name for f in sorted(scripts.rglob("*.py"))
              if "input(" in f.read_text(encoding="utf-8") or "getpass" in f.read_text(encoding="utf-8")]
    assert asking == []


# --- the header takes no comment; one card can be taken out whole; a stage Role's folder is not cited ---

L22 = ("line %d: # in the header: a header line may not hold the # character (a number sign); remove it, or put the "
       "words in the body")


def test_a_comment_in_the_header_is_refused_by_line(feature_pkg):
    head = HEAD.replace("schema_version: 1", "schema_version: 1  # %s" % MARKER).replace(
        "    format: standard", "    format: standard\n# %s" % MARKER)
    msg = problems(feature_pkg, head + CARD)
    assert msg.split("\n")[1:] == ["  - " + L22 % 2, "  - " + L22 % 6]
    assert MARKER not in msg
    assert plan.examine(feature_pkg, SLUG).problems == [L22 % 2, L22 % 6]


def test_a_number_sign_in_the_body_is_not_a_header_comment(feature_pkg):
    loaded = loads(feature_pkg, CARD.replace("Build it.", "Build it, see issue # 12 # and so on."))
    assert list(loaded.cards) == ["store"]


def test_card_text_is_exactly_the_cards_section(feature_pkg):
    first = card("store", task="Build it.\n\n```\n## api\n### Needs\n```\nMore.", done="- Tests pass.")
    second = card("api", task="The second.", done="- It works.\n")
    write_plan(feature_pkg, HEAD_TWO + "# A title\n\nAn overview.\n\n" + first + "\n" + second)
    assert plan.card_text(feature_pkg, SLUG, "store") == first + "\n"
    assert plan.card_text(feature_pkg, SLUG, "api") == second
    assert plan.card_text(feature_pkg, SLUG, "store").startswith("## store\n\n### Task\nBuild it.")
    for text in (plan.card_text(feature_pkg, SLUG, "store"), plan.card_text(feature_pkg, SLUG, "api")):
        assert "schema_version" not in text and "An overview." not in text  # never the header, never the overview


def test_card_text_keeps_the_files_own_line_endings(feature_pkg):
    text = (HEAD + CARD).replace("\n", "\r\n")
    write_plan(feature_pkg, text).write_bytes(text.encode("utf-8"))
    assert plan.card_text(feature_pkg, SLUG, "store") == CARD.replace("\n", "\r\n")


def test_card_text_is_refused_for_a_task_the_plan_does_not_have(feature_pkg):
    write_plan(feature_pkg, HEAD + CARD)
    for task in ("api", MARKER, "package", ""):
        with pytest.raises(MasterworkError) as exc:
            plan.card_text(feature_pkg, SLUG, task)
        assert MARKER not in str(exc.value)


def test_a_card_may_not_cite_a_stage_roles_folder(feature_pkg, tmp_path, monkeypatch):
    import json

    from masterwork import escalation

    roster = dict(escalation.load_roster())
    roster["engineer"] = {"artifacts": ["package:factory/*/build.md", "package:engineer/"], "reads": []}
    path = tmp_path / "roster.json"
    path.write_text(json.dumps({"roles": roster}), encoding="utf-8")
    monkeypatch.setattr(escalation, "ROSTER_PATH", path)
    msg = problems(feature_pkg, HEAD + card("store", needs=(
        "`package:spec.md`", "`package:engineer/store/notes.md` what the build left",
        "`package:technical-architect/design.md` the design")))
    assert msg.split("\n")[1:] == ["  - " + L11 % (2, "unknown Role")]
