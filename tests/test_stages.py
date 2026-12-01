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
REVIEW_OF_PACKAGE = "---\ntask: package\nstage: package-review\nstep: 9\noutcome: pass\n---\nAll of it reads well.\n"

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
SF10 = "the parts of a %s file must be %s, each once and in that order; the problem is at line %d"
SF11 = 'line %d: only blank lines may come between the header and the first part; start the body with "## %s"'
SF12 = 'the "%s" part is empty; write what belongs there, or "- None." if nothing does'
SF13 = ('the %s part names no command; add an item that starts with "- " and puts the command that was run in '
        'backticks, then what happened')
SF14 = ('the file says outcome: fail, so the %s part needs at least one item; list what failed, each item starting '
        'with "- "')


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
    assert found(REVIEW_OF_PACKAGE, "package-review", "check", "pass") == []


def test_the_contracts_are_the_three_standard_stages():
    assert sorted(stages.CONTRACTS) == ["build", "review", "test"]
    assert stages.CONTRACTS["build"].parts == ("Built", "Checked", "Left open", "Untrusted content noticed")
    assert stages.CONTRACTS["test"].parts == ("Ran", "Results", "Untrusted content noticed")
    assert stages.CONTRACTS["review"].parts == ("Looked at", "Findings", "Untrusted content noticed")
    assert stages.keys("build", "work") == ("task", "stage", "step")
    assert stages.keys("test", "check") == stages.keys("review", "check") == (
        "task", "stage", "step", "outcome", "changes")
    assert stages.keys("package-review", "check") == ("task", "stage", "step", "outcome")


def test_a_header_key_the_stage_does_not_define_is_refused_by_rule():
    text = BUILD.replace("step: 3\n", "step: 3\n%s: yes\nstep: 3\nnotes:\n  - %s\n" % (MARKER, MARKER))
    problems = found(text)
    assert problems == [SF1 % (n, "build", "task, stage and step") for n in (5, 6, 7, 8)]
    assert MARKER not in "\n".join(problems)  # the allowed keys are named, the key that was written is not
    assert found(TEST.replace("outcome: pass\n", "outcome: pass\nreviewer: x\n"), "test", "check", "pass") == [
        SF1 % (6, "test", "task, stage, step, outcome and changes")]
    assert found(REVIEW_OF_PACKAGE.replace("outcome: pass\n", "outcome: pass\nchanges: %s\n" % SHA),
                 "package-review", "check", "pass") == [
        SF1 % (6, "package-review", "task, stage, step and outcome")]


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
    assert found(swapped) == [SF13 % "Checked", SF10 % ("build", BUILD_PARTS, 11)]
    twice = BUILD.replace("## Left open", "## Checked")
    assert found(twice) == [SF10 % ("build", BUILD_PARTS, 15), SF9 % ("build", "Left open", "Left open")]
    other = BUILD.replace("## Left open", "## %s" % MARKER)
    assert found(other) == [SF10 % ("build", BUILD_PARTS, 15), SF9 % ("build", "Left open", "Left open")]
    assert found(TEST.replace("## Ran", "## Checked"), "test", "check", "pass") == [
        SF10 % ("test", '"Ran", "Results" and "Untrusted content noticed"', 9), SF9 % ("test", "Ran", "Ran")]
    assert found(REVIEW.replace("## Looked at", "## Read"), "review", "check", "pass") == [
        SF10 % ("review", '"Looked at", "Findings" and "Untrusted content noticed"', 9),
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


def test_a_stage_without_a_contract_keeps_todays_parts():
    assert found("---\ntask: package\nstage: package-review\nstep: 9\noutcome: fail\n---\n## Anything\n\nProse.\n",
                 "package-review", "check", "fail") == []
    text = REVIEW_OF_PACKAGE.replace("outcome: pass\n", "outcome: pass # %s\nmore: 1\n" % MARKER).replace(
        "reads well.", "reads well in %s/x​." % ROOT)
    assert found(text, "package-review", "check", "pass") == [
        SF6 % (8, 0x200B), SF5 % 5, SF1 % (6, "package-review", "task, stage, step and outcome"), SF7 % 8]


def test_all_problems_are_listed_at_once_and_in_order():
    text = ("---\ntask: store\nstage: test # x\nstep: 4\noutcome: fail\nextra: 1\n---\nStray ​ text.\n\n## Results\n\n"
            "Prose in %s.\n\n## Ran\n\n- nothing\n\n## Results\n" % HOME)
    assert found(text, "test", "check", "fail") == [
        SF6 % (8, 0x200B), SF5 % 3, SF1 % (6, "test", "task, stage, step, outcome and changes"), SF3, SF8 % 12,
        SF11 % (8, "Ran"), SF14 % "Results",
        SF10 % ("test", '"Ran", "Results" and "Untrusted content noticed"', 14),
        SF10 % ("test", '"Ran", "Results" and "Untrusted content noticed"', 18),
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
