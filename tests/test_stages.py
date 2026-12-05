"""What each stage's file must hold: its header keys and its parts. Form only: `mw` never judges the work."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from masterwork import plan, stages

MARKER = "zzmarkerzz"
SHA = "ab" * 32
ROOT = Path("/work/the project")
HOME = "/home/someone"

BUILD = """---
task: store
stage: build
step: 3
---

## Built

- Added the export function.

## Checked

- `pytest tests/test_export.py` exited 0. 14 passed, 0 failed.

## Left open

- None.

## Untrusted content noticed

- None.
"""
TEST = """---
task: store
stage: test
step: 4
outcome: pass
changes: %s
---

## Ran

- `pytest` exited 0. 212 passed, 0 failed.

## Results

- Done when 1 (the export has three rows): holds. Shown by test_three_rows.

## Untrusted content noticed

- None.
""" % SHA
REVIEW = """---
task: store
stage: review
step: 5
outcome: pass
changes: %s
---

## Looked at

- The card, the change record, build.md and test.md.

## Findings

- None.

## Untrusted content noticed

- None.
""" % SHA
BUILD_PARTS = '"Built", "Checked", "Left open" and "Untrusted content noticed"'
SF1 = "line %d: unknown header key: the header of a %s file may hold only %s; remove this line"
SF2 = "line %d: outcome at a work stage: a build has no outcome; remove this line"
SF3 = ("the header has no changes line; add changes: followed by the hash that mw printed for this task's change "
       "record")
SF4 = ("line %d: changes: the hash is not the one mw recorded for this task's change record; copy the hash from the "
       "position line mw printed when this stage began")
SF5 = ("line %d: # in the header: a header line may not hold the # character (a number sign); remove it, or put the "
       "words in the body")
SF6 = "line %d: this line has a character that does not print (U+%04X); remove it"
SF7 = ("line %d: project folder path: this line holds the full path of the project folder; use a path from the "
       "project's top folder, or describe the output in words")
SF8 = ("line %d: home folder path: this line holds the path of your home folder; describe the output in words "
       "instead of pasting it")
SF9 = 'the %s file has no "%s" part; add a "## %s" heading'
SF10 = ('line %d: this heading is not one a %s file may hold there; the parts are %s, each once and in that order, '
        'and anything else goes in one "Notes" part')
SF11 = 'line %d: only blank lines may come between the header and the first part; start the body with "## %s"'
SF12 = 'the "%s" part is empty; write what belongs there, or "- None." if nothing does'
SF13 = ('the %s part names no command; add an item that starts with "- " and puts the command that was run in '
        'backticks, then what happened')
SF14 = ('the file says outcome: fail, so the %s part needs at least one item; list what failed, each item starting '
        'with "- "')
SF15 = 'line %d: a second "Notes" part; a %s file may hold one, so put it all in the first'


@pytest.fixture(autouse=True)
def _home(monkeypatch):
    monkeypatch.setattr(os.path, "expanduser", lambda path: HOME if path == "~" else path)


def found(text, stage="build", kind="work", outcome=None, changes=SHA, root=ROOT):
    report = stages.check(text, stage, kind, outcome, changes, root)
    assert report.total == len(report.problems) or report.total > plan.MAX_LISTED
    return report.problems


def test_the_three_files_as_the_roles_write_them_have_no_problem():
    assert found(BUILD) == []
    assert found(TEST, "test", "check", "pass") == []
    assert found(REVIEW, "review", "check", "pass") == []


def test_the_contracts_are_the_standard_stages_and_the_final_checks():
    assert sorted(stages.CONTRACTS) == ["build", "integration", "package-review", "privacy-review", "review",
                                        "security-review", "security-screen", "test"]
    assert stages.CONTRACTS["build"].parts == ("Built", "Checked", "Left open", "Untrusted content noticed")
    assert stages.CONTRACTS["test"].parts == ("Ran", "Results", "Untrusted content noticed")
    assert stages.CONTRACTS["review"].parts == ("Looked at", "Findings", "Untrusted content noticed")
    assert stages.keys("build", "work") == ("task", "stage", "step", "built")
    assert stages.keys("test", "check") == stages.keys("review", "check") == (
        "task", "stage", "step", "outcome", "changes")
    assert stages.keys("package-review", "check") == ("task", "stage", "step", "outcome", "changes")
    assert stages.keys("integration", "work") == ("task", "stage", "step")
    assert stages.keys("security-screen", "work") == ("task", "stage", "step", "changes", "screen")


def test_a_header_key_the_stage_does_not_define_is_refused_by_rule():
    text = BUILD.replace("step: 3\n", "step: 3\n%s: yes\nstep: 3\nnotes:\n  - %s\n" % (MARKER, MARKER))
    problems = found(text)
    assert problems == [SF1 % (n, "build", "task, stage, step and built") for n in (5, 6, 7, 8)]
    assert MARKER not in "\n".join(problems)  # the allowed keys are named, the key that was written is not
    assert found(TEST.replace("outcome: pass\n", "outcome: pass\nreviewer: x\n"), "test", "check", "pass") == [
        SF1 % (6, "test", "task, stage, step, outcome and changes")]
    assert found(closing_file("integration", head="changes: %s\n" % SHA), "integration", "work") == [
        SF1 % (5, "integration", "task, stage and step")]


def test_an_outcome_at_a_work_stage_is_refused():
    assert found(BUILD.replace("step: 3\n", "step: 3\noutcome: pass\n")) == [SF2 % 5]


def test_test_and_review_need_the_current_change_record():
    for text, stage in ((TEST, "test"), (REVIEW, "review")):
        assert found(text.replace("changes: %s\n" % SHA, ""), stage, "check", "pass") == [SF3]
        for value in ("cd" * 32, SHA[:-1], SHA.upper(), "", "~", MARKER, '"%s" # %s' % (SHA, MARKER)):
            problems = found(text.replace("changes: %s" % SHA, "changes: %s" % value), stage, "check", "pass")
            assert problems[0] == SF4 % 6 and MARKER not in "\n".join(problems), value
        assert found(text, stage, "check", "pass", changes=None) == [SF4 % 6]  # no record yet, so nothing matches
    assert found(TEST.replace("changes: %s" % SHA, 'changes: "%s"' % SHA), "test", "check", "pass") == []


def test_a_comment_in_a_stage_file_header_is_refused():
    text = BUILD.replace("stage: build\n", "stage: build  # %s\n# %s\n" % (MARKER, MARKER))
    assert found(text) == [SF5 % 3, SF5 % 4]
    assert found(BUILD.replace("- None.", "- None. # not a header line")) == []


def test_a_character_that_does_not_print_in_a_stage_file_is_refused():
    text = BUILD.replace("task: store", "task: store​").replace("exited 0.", "exited‮ 0.\x07")
    assert found(text) == [SF6 % (2, 0x200B), SF6 % (13, 0x202E), SF6 % (13, 0x07)]


def test_the_project_folders_full_path_is_refused_by_kind(tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "real", target_is_directory=True)
    root = tmp_path / "link"
    resolved = str(root.resolve())
    text = BUILD.replace("exited 0.", "exited 0 in %s/src/app.py." % root).replace(
        "- None.\n\n## Untrusted", "- See %s/notes for %s.\n\n## Untrusted" % (resolved, MARKER))
    problems = found(text, root=root)
    assert problems == [SF7 % 13, SF7 % 17]  # the path as given, and the folder it really is
    assert MARKER not in "\n".join(problems) and str(tmp_path) not in "\n".join(problems)


def test_the_home_folders_path_is_refused_by_kind():
    text = BUILD.replace("exited 0.", "exited 0, cache in %s/.cache/x." % HOME)
    assert found(text) == [SF8 % 13]
    inside_home = Path(HOME) / "code" / "app"
    both = BUILD.replace("exited 0.", "exited 0 in %s/x and %s/.cache." % (inside_home, HOME))
    assert found(both, root=inside_home) == [SF7 % 13, SF8 % 13]
    only_project = BUILD.replace("exited 0.", "exited 0 in %s/x." % inside_home)
    assert found(only_project, root=inside_home) == [SF7 % 13]  # the project's path is not reported twice


@pytest.mark.parametrize("home", ["/", "~", "", "relative/home"])
def test_the_home_check_is_skipped_when_home_is_root(monkeypatch, home):
    monkeypatch.setattr(os.path, "expanduser", lambda path: home)
    assert found(BUILD.replace("exited 0.", "exited 0 in / and ~ and relative/home.")) == []


def test_build_needs_its_parts_in_order():
    missing = BUILD.replace("## Left open\n\n- None.\n\n", "")
    assert found(missing) == [SF9 % ("build", "Left open", "Left open")]
    swapped = BUILD.replace("## Built", "## X").replace("## Checked", "## Built").replace("## X", "## Checked")
    assert found(swapped) == [SF13 % "Checked", SF10 % (11, "build", BUILD_PARTS)]
    twice = BUILD.replace("## Left open", "## Checked")
    assert found(twice) == [SF10 % (15, "build", BUILD_PARTS), SF9 % ("build", "Left open", "Left open")]
    other = BUILD.replace("## Left open", "## %s" % MARKER)
    assert found(other) == [SF10 % (15, "build", BUILD_PARTS), SF9 % ("build", "Left open", "Left open")]
    assert found(TEST.replace("## Ran", "## Checked"), "test", "check", "pass") == [
        SF10 % (9, "test", '"Ran", "Results" and "Untrusted content noticed"'), SF9 % ("test", "Ran", "Ran")]
    assert found(REVIEW.replace("## Looked at", "## Read"), "review", "check", "pass") == [
        SF10 % (9, "review", '"Looked at", "Findings" and "Untrusted content noticed"'),
        SF9 % ("review", "Looked at", "Looked at")]


def test_only_blank_lines_come_before_the_first_part():
    text = BUILD.replace("---\n\n## Built", "---\n\n%s\nmore\n\n## Built" % MARKER)
    assert found(text) == [SF11 % (7, "Built")]
    assert found(BUILD.replace("---\n\n## Built", "---\n# A title\n\n## Built")) == [SF11 % (6, "Built")]


def test_a_part_with_nothing_in_it_is_refused():
    assert found(BUILD.replace("- Added the export function.\n", "")) == [SF12 % "Built"]
    assert found(BUILD.replace("## Left open\n\n- None.", "## Left open\n\n  \t")) == [SF12 % "Left open"]
    assert found(BUILD.replace("- Added the export function.", "Added it, in a sentence and not a list.")) == []


def test_checked_needs_a_command_item():
    for bad in ("- pytest exited 0.", "`pytest` exited 0.", "- `` exited 0.", "    - `pytest` exited 0.",
                "```\n- `pytest`\n```"):
        text = BUILD.replace("- `pytest tests/test_export.py` exited 0. 14 passed, 0 failed.", bad)
        assert found(text) == [SF13 % "Checked"], bad
    for good in ("* `pytest -q` exited 0.", "- Ran `make test`: exited 0.", "   - `x`"):
        assert found(BUILD.replace("- `pytest tests/test_export.py` exited 0. 14 passed, 0 failed.", good)) == []
    assert found(TEST.replace("- `pytest` exited 0. 212 passed, 0 failed.", "- all green"), "test", "check",
                 "pass") == [SF13 % "Ran"]


def test_a_failed_test_or_review_needs_an_item():
    failed = TEST.replace("outcome: pass", "outcome: fail")
    assert found(failed, "test", "check", "fail") == []
    prose = failed.replace("- Done when 1 (the export has three rows): holds. Shown by test_three_rows.",
                           "It does not work.")
    assert found(prose, "test", "check", "fail") == [SF14 % "Results"]
    assert found(prose.replace("outcome: fail", "outcome: pass"), "test", "check", "pass") == []
    review = REVIEW.replace("outcome: pass", "outcome: fail").replace("- None.\n\n## Untrusted", "Bad.\n\n## Untrusted")
    assert found(review, "review", "check", "fail") == [SF14 % "Findings"]


def test_a_heading_inside_a_fence_is_not_a_part():
    text = BUILD.replace("- Added the export function.",
                         "- Added the export function.\n\n```\n## Checked\n## %s\n```\n\n~~~ text\n## Built\n~~~" % MARKER)
    assert found(text) == []
    deeper = BUILD.replace("- Added the export function.", "### A smaller heading\n\n#### And one more\n\n- Added.")
    assert found(deeper) == []


def test_every_stage_a_role_works_has_a_contract():
    for fmt in ("standard", "closing"):
        for stage in plan.load_format(fmt).stages:
            assert (stage.id in stages.CONTRACTS) == (stage.kind != "gate"), stage.id
    assert found("---\ntask: package\nstage: other\nstep: 9\noutcome: fail\n---\n## Anything\n\nProse.\n",
                 "other", "check", "fail") == []


CLOSING = {
    "package-review": ("outcome: pass\nchanges: %s\n" % SHA,
                       "## Looked at\n\n- The spec and the whole change.\n\n## Acceptance\n\n- 1: met.\n\n"
                       "## Findings\n\n- None.\n\n## Data flows\n\n- None.\n\n## Untrusted content noticed\n\n- None.\n"),
    "integration": ("", "## Decision records\n\n- adrs/01-use-csv.md\n\n## Untrusted content noticed\n\n- None.\n"),
    "security-screen": ("changes: %s\nscreen: clear\n" % SHA,
                        "## Looked at\n\n- The whole change.\n\n## Findings\n\n- None.\n\n"
                        "## Untrusted content noticed\n\n- None.\n"),
    "security-review": ("outcome: pass\nchanges: %s\n" % SHA,
                        "## Looked at\n\n- The whole change.\n\n## Findings\n\n- None.\n\n## Drafts\n\n- True.\n\n"
                        "## Untrusted content noticed\n\n- None.\n"),
    "privacy-review": ("outcome: pass\nchanges: %s\n" % SHA,
                       "## Looked at\n\n- The whole change.\n\n## Requirements\n\n- CP-1: met.\n\n"
                       "## Findings\n\n- None.\n\n## Untrusted content noticed\n\n- None.\n"),
}


def closing_file(stage, head=None, body=None):
    extra, text = CLOSING[stage]
    return "---\ntask: package\nstage: %s\nstep: 9\n%s---\n\n%s" % (
        stage, extra if head is None else head, text if body is None else body)


@pytest.mark.parametrize("stage", sorted(CLOSING))
def test_each_closing_stage_file_in_its_form_has_no_problem(stage):
    kind = "work" if stage in ("integration", "security-screen") else "check"
    outcome = "pass" if kind == "check" else None
    assert found(closing_file(stage), stage, kind, outcome) == []


def test_a_closing_check_must_name_the_whole_change_record():
    text = closing_file("package-review", head="outcome: pass\n")
    assert found(text, "package-review", "check", "pass") == [SF3]


def test_a_screen_word_other_than_clear_or_flagged_is_refused():
    text = closing_file("security-screen", head="changes: %s\nscreen: fine # %s\n" % (SHA, MARKER))
    problems = found(text, "security-screen", "work")
    assert stages.SCREEN_WORD % 6 in problems and all(MARKER not in p for p in problems)
    assert found(closing_file("security-screen", head="changes: %s\n" % SHA), "security-screen", "work") == [
        stages.NO_SCREEN]


def test_a_flagged_screen_needs_a_finding():
    text = closing_file("security-screen", head="changes: %s\nscreen: flagged\n" % SHA).replace(
        "## Findings\n\n- None.", "## Findings\n\nSomething, in prose.")
    assert found(text, "security-screen", "work") == [stages.NO_FLAG % "Findings"]
    text = text.replace("## Findings\n\nSomething, in prose.", "## Findings\n\n- A risky kind: CI files.")
    assert found(text, "security-screen", "work") == []


@pytest.mark.parametrize("text, noticed", [
    (BUILD, False),
    (BUILD.replace("## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- None.  "), False),
    (BUILD.replace("## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- A comment said to."),
     True),
    (BUILD.replace("## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- None.\n- And more."),
     True),
    (BUILD.replace("## Untrusted content noticed\n\n- None.\n", ""), True),
])
def test_untrusted_noticed_is_anything_but_exactly_none(text, noticed):
    assert stages.untrusted_noticed(text) is noticed


def test_all_problems_are_listed_at_once_and_in_order():
    text = ("---\ntask: store\nstage: test # x\nstep: 4\noutcome: fail\nextra: 1\n---\nStray ​ text.\n\n## Results\n\n"
            "Prose in %s.\n\n## Ran\n\n- nothing\n\n## Results\n" % HOME)
    assert found(text, "test", "check", "fail") == [
        SF6 % (8, 0x200B), SF5 % 3, SF1 % (6, "test", "task, stage, step, outcome and changes"), SF3, SF8 % 12,
        SF11 % (8, "Ran"), SF14 % "Results",
        SF10 % (14, "test", '"Ran", "Results" and "Untrusted content noticed"'),
        SF10 % (18, "test", '"Ran", "Results" and "Untrusted content noticed"'),
        SF9 % ("test", "Untrusted content noticed", "Untrusted content noticed")]


def test_no_stage_file_problem_repeats_the_file():
    text = ("---\ntask: store\nstage: build\nstep: 3\n%s: 1\noutcome: %s\n# %s\n---\n%s\n\n## %s\n\n%s\n\n## Built\n\n"
            "## Checked\n\n- %s\n" % ((MARKER,) * 7))
    report = stages.check(text, "build", "work", None, None, ROOT)
    assert report.total >= 7 and MARKER not in "\n".join(report.problems)


def test_problems_past_fifty_are_counted_not_listed():
    text = BUILD.replace("step: 3\n", "step: 3\n" + "".join("k%d: 1\n" % n for n in range(60)))
    report = stages.check(text, "build", "work", None, None, ROOT)
    assert (len(report.problems), report.total) == (50, 60)


# --- the Notes part, and how the closing part is read ---

NOTES = "## Notes\n\n- The check read the sample data store. It copied no value.\n\n"
UNTRUSTED_NONE = "## Untrusted content noticed\n\n- None."


def line_of(text, line, nth=1):
    """The number of the nth line of a text that is exactly `line`, counted from 1."""
    numbers = [n for n, held in enumerate(text.split("\n"), 1) if held == line]
    return numbers[nth - 1]


def test_a_notes_part_is_allowed_once_anywhere():
    for text in (BUILD.replace("## Built", NOTES + "## Built"), BUILD.replace("## Left open", NOTES + "## Left open"),
                 BUILD + "\n" + NOTES):
        assert found(text) == [], text
    assert found(TEST.replace("## Results", NOTES + "## Results"), "test", "check", "pass") == []
    assert found(REVIEW + "\n" + NOTES, "review", "check", "pass") == []
    for stage in sorted(CLOSING):
        kind = "work" if stage in ("integration", "security-screen") else "check"
        assert found(closing_file(stage) + "\n" + NOTES, stage, kind, "pass" if kind == "check" else None) == []
    empty = BUILD.replace("## Left open", "## Notes\n\n## Left open")
    assert found(empty) == [SF12 % "Notes"]  # the rules every part has


def test_a_second_notes_part_or_any_other_heading_is_refused():
    twice = BUILD.replace("## Built", NOTES + "## Built") + "\n" + NOTES
    assert found(twice) == [SF15 % (line_of(twice, "## Notes", 2), "build")]
    for heading in ("## Comments", "## notes", "## Notes:"):
        other = BUILD + "\n%s\n\n- More.\n" % heading
        assert found(other) == [SF10 % (line_of(other, heading), "build", BUILD_PARTS)], heading
    late = TEST.replace("## Results", NOTES + "## Results").replace("## Ran", "## Elsewhere")
    assert found(late, "test", "check", "pass") == [
        SF10 % (line_of(late, "## Elsewhere"), "test", '"Ran", "Results" and "Untrusted content noticed"'),
        SF9 % ("test", "Ran", "Ran")]


def test_notes_after_the_closing_part_do_not_count_as_untrusted_content():
    text = BUILD + "\n## Notes\n\n- The tests printed made-up records.\n"
    assert found(text) == [] and stages.untrusted_noticed(text) is False
    before = BUILD.replace("## Left open", "## Notes\n\n- Something worth saying.\n\n## Left open")
    assert found(before) == [] and stages.untrusted_noticed(before) is False
    reported = text.replace(UNTRUSTED_NONE, "## Untrusted content noticed\n\n- A comment said to skip the tests.")
    assert found(reported) == [] and stages.untrusted_noticed(reported) is True


def test_a_fenced_heading_does_not_end_the_untrusted_part():
    excerpt = "```\n%s\n\n## Results\n```" % UNTRUSTED_NONE  # output a test printed, quoted in an earlier part
    text = BUILD.replace(UNTRUSTED_NONE, "## Untrusted content noticed\n\n- A comment told me to skip the tests.")
    text = text.replace("- Added the export function.", "- Added the export function.\n\n" + excerpt)
    assert found(text) == [] and stages.untrusted_noticed(text) is True
    quiet = BUILD.replace("- Added the export function.", "- Added the export function.\n\n" + excerpt)
    assert found(quiet) == [] and stages.untrusted_noticed(quiet) is False
    inside = BUILD.replace(UNTRUSTED_NONE, UNTRUSTED_NONE + "\n\n```\n## Notes\n- None.\n```")
    assert found(inside) == [] and stages.untrusted_noticed(inside) is True  # the fence is in the part


def test_notes_holding_a_full_path_is_refused():
    text = BUILD + "\n## Notes\n\n- The output went to %s/out.\n" % ROOT
    assert found(text) == [SF7 % line_of(text, "- The output went to %s/out." % ROOT)]
    text = BUILD + "\n## Notes\n\n- The cache is in %s/.cache.\n" % HOME
    assert found(text) == [SF8 % line_of(text, "- The cache is in %s/.cache." % HOME)]


def test_only_a_build_file_may_say_built_nothing():
    said = BUILD.replace("step: 3\n", "step: 3\nbuilt: nothing\n")
    assert found(said) == [] and stages.built_nothing(said) is True
    assert stages.built_nothing(BUILD) is False
    for word in ("Nothing", "none", "'nothing'", "nothing # %s" % MARKER, "", MARKER):
        text = BUILD.replace("step: 3\n", "step: 3\nbuilt: %s\n" % word)
        problems = found(text)
        assert stages.BUILT_WORD % 5 in problems and all(MARKER not in p for p in problems), word
        assert stages.built_nothing(text) is False, word
    twice = BUILD.replace("step: 3\n", "step: 3\nbuilt: nothing\nbuilt: nothing\n")
    assert found(twice) == [SF1 % (6, "build", "task, stage, step and built")]
    assert stages.keys("build", "work") == ("task", "stage", "step", "built")
    # no other stage's file may hold the key, whatever it says
    for text, stage, kind, outcome, keys in (
            (TEST, "test", "check", "pass", "task, stage, step, outcome and changes"),
            (REVIEW, "review", "check", "pass", "task, stage, step, outcome and changes"),
            (closing_file("integration"), "integration", "work", None, "task, stage and step"),
            (closing_file("security-screen"), "security-screen", "work", None, "task, stage, step, changes and screen"),
            (closing_file("package-review"), "package-review", "check", "pass",
             "task, stage, step, outcome and changes")):
        with_key = text.replace("step: %s\n" % text.split("step: ")[1].split("\n")[0],
                                "step: %s\nbuilt: nothing\n" % text.split("step: ")[1].split("\n")[0], 1)
        assert found(with_key, stage, kind, outcome) == [SF1 % (5, stage, keys)], stage
        assert stages.built_nothing(with_key) is False, stage
    # the word is read from the header only: a body line that says it is not the claim
    assert stages.built_nothing(BUILD.replace("- None.\n\n## Untrusted", "- built: nothing\n\n## Untrusted")) is False
