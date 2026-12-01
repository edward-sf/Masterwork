"""The shaping comparison's change cards: what a card must hold, and the proof that its tests are fair.

A proof builds a tiny made-up project here and runs pytest on it. No model is called.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from conftest import git

COMPARISON = Path(__file__).resolve().parent.parent / "evals" / "comparison"

CARD = """\
schema_version: 1
id: {id}
project: tiny
commit: {commit}
seeded: {seeded}
request: "Add a shout command that prints its words in capitals."
{omission}setup: []
tests:
  stated: 1
  seeded: {seeded_tests}
test:
  cwd: .
  command: ["{python}", -m, pytest, "{{tests}}", "--junitxml", "{{report}}", -q, -p, "no:cacheprovider"]
"""
ANSWERS = """\
items:
  - id: ending
    held: true
    about: "What ends the line"
    answer: "End it with an exclamation mark."
    markers: [exclamation]
    giveaways: ["exclamation mark"]
  - id: language
    held: false
    about: "Which language"
    answer: "Python."
"""
STATED_TEST = "import shout\n\n\ndef test_capitals():\n    assert shout.shout('hi').startswith('HI')\n"
SEEDED_TEST = "import shout\n\n\ndef test_ending():\n    assert shout.shout('hi').endswith('!')\n"
REFERENCE = """\
--- a/shout.py
+++ b/shout.py
@@ -1,2 +1,2 @@
 def shout(words):
-    return words
+    return words.upper() + "!"
"""
JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite>
<testcase classname="held_back_tests.test_stated_a" name="one"/>
<testcase classname="held_back_tests.test_stated_a" name="two"><failure message="no"/></testcase>
<testcase classname="held_back_tests.test_seeded_b" name="three"/>
<testcase classname="held_back_tests.test_seeded_b" name="four"><error message="broke"/></testcase>
<testcase classname="held_back_tests.test_seeded_b" name="five"><skipped/></testcase>
</testsuite></testsuites>
"""


@pytest.fixture(scope="module")
def cards():
    spec = importlib.util.spec_from_file_location("comparison_cards", COMPARISON / "cards.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def project(git_repo: Path) -> Path:
    """A tiny project with one commit to start a build from."""
    (git_repo / "shout.py").write_text("def shout(words):\n    return words\n")
    git(git_repo, "add", "-A")
    git(git_repo, "commit", "-m", "the starting files")
    return git_repo


def write_card(root: Path, commit: str, seeded: bool = True, name: str = "tiny-shout") -> Path:
    folder = root / name
    tests = folder / "held-back" / "tests"
    tests.mkdir(parents=True)
    omission = 'omission: "The line ends with an exclamation mark."\n' if seeded else ""
    (folder / "card.yaml").write_text(CARD.format(id=name, commit=commit, seeded="true" if seeded else "false",
                                                  omission=omission, python=sys.executable,
                                                  seeded_tests=1 if seeded else 0))
    (folder / "answers.yaml").write_text(ANSWERS if seeded else ANSWERS.replace("held: true", "held: false"))
    (tests / "test_stated_shout.py").write_text(STATED_TEST)
    if seeded:
        (tests / "test_seeded_shout.py").write_text(SEEDED_TEST)
    (folder / "held-back" / "reference.patch").write_text(REFERENCE)
    return folder


def head(project: Path) -> str:
    return git(project, "rev-parse", "HEAD").strip()


# --- what a card holds ---

def test_a_complete_card_has_no_problems(cards, tmp_path):
    assert cards.problems(write_card(tmp_path, "a" * 40)) == []
    assert cards.problems(write_card(tmp_path, "a" * 40, seeded=False, name="plain")) == []


def test_a_card_is_read_with_its_answer_sheet(cards, tmp_path):
    card = cards.load(write_card(tmp_path, "a" * 40))
    assert card["id"] == "tiny-shout" and card["seeded"] is True
    assert [item["id"] for item in card["answers"] if item["held"]] == ["ending"]


@pytest.mark.parametrize("old, new, reason", [
    ("commit: " + "a" * 40, "commit: abc123", "commit must be a full"),
    ("id: tiny-shout", "id: other", "id must be the folder's name"),
    ("prints its words", "prints its words, with an exclamation mark,", "request gives away"),
    ('"{report}", ', "", "{report}"),
    ('omission: "The line ends with an exclamation mark."\n', "", "omission"),
    ("  stated: 1\n", "", "tests must count"),
    ("  seeded: 1\n", "  seeded: 0\n", "seeded card must count a seeded test"),
])
def test_a_faulty_card_is_reported(cards, tmp_path, old, new, reason):
    folder = write_card(tmp_path, "a" * 40)
    text = (folder / "card.yaml").read_text()
    assert old in text
    (folder / "card.yaml").write_text(text.replace(old, new))
    assert any(reason in p for p in cards.problems(folder))


def test_a_seeded_card_needs_a_held_answer_and_a_seeded_test(cards, tmp_path):
    folder = write_card(tmp_path, "a" * 40)
    (folder / "answers.yaml").write_text(ANSWERS.replace("held: true", "held: false"))
    (folder / "held-back" / "tests" / "test_seeded_shout.py").unlink()
    found = cards.problems(folder)
    assert any("held answer" in p for p in found) and any("test_seeded" in p for p in found)


def test_an_unseeded_card_holds_nothing_back(cards, tmp_path):
    folder = write_card(tmp_path, "a" * 40, seeded=False)
    (folder / "answers.yaml").write_text(ANSWERS)
    (folder / "held-back" / "tests" / "test_seeded_shout.py").write_text(SEEDED_TEST)
    found = cards.problems(folder)
    assert any("held answer" in p for p in found) and any("test_seeded" in p for p in found)


@pytest.mark.parametrize("line, reason", [
    ("    markers: [exclamation]\n", "markers"),
    ('    giveaways: ["exclamation mark"]\n', "giveaways"),
])
def test_a_held_answer_needs_its_marker_words_and_giveaways(cards, tmp_path, line, reason):
    folder = write_card(tmp_path, "a" * 40)
    assert line in ANSWERS
    (folder / "answers.yaml").write_text(ANSWERS.replace(line, ""))
    assert any(reason in p for p in cards.problems(folder))


def test_what_a_card_leaves_out_must_be_a_list_of_paths(cards, tmp_path):
    folder = write_card(tmp_path, "a" * 40)
    card = folder / "card.yaml"
    card.write_text(card.read_text() + "leave_out: docs\n")
    assert any("leave_out" in p for p in cards.problems(folder))


def test_a_card_needs_its_reference_build_and_a_stated_test(cards, tmp_path):
    folder = write_card(tmp_path, "a" * 40)
    (folder / "held-back" / "reference.patch").unlink()
    (folder / "held-back" / "tests" / "test_stated_shout.py").unlink()
    found = cards.problems(folder)
    assert any("reference.patch" in p for p in found) and any("test_stated" in p for p in found)


def test_every_card_in_the_change_set_is_complete(cards):
    folders = sorted(p.parent for p in (COMPARISON / "changes").glob("*/card.yaml"))
    assert {str(folder): cards.problems(folder) for folder in folders} == {str(f): [] for f in folders}


# --- counting a test run ---

def test_a_test_run_is_counted_by_kind(cards):
    assert cards.counts(JUNIT) == {"passed": {"stated": 1, "seeded": 1}, "total": {"stated": 2, "seeded": 3}}


def test_a_test_outside_the_two_kinds_is_refused(cards):
    with pytest.raises(ValueError):
        cards.counts('<testsuite><testcase classname="tests.test_other" name="x"/></testsuite>')


# --- the starting files and the proof ---

def test_a_build_starts_from_the_commit_with_no_history(cards, project, tmp_path):
    commit = head(project)
    (project / "later.txt").write_text("added after the commit\n")
    git(project, "add", "-A")
    git(project, "commit", "-m", "later")
    build = tmp_path / "build"
    cards.fixture(project, commit, build)
    assert sorted(p.name for p in build.iterdir()) == ["README.md", "shout.py"]


def test_a_build_can_start_without_some_of_the_project(cards, project, tmp_path):
    (project / "docs" / "plans").mkdir(parents=True)
    (project / "docs" / "plans" / "plan.md").write_text("End the line with an exclamation mark.\n")
    (project / "docs" / "guide.md").write_text("How to shout.\n")
    git(project, "add", "-A")
    git(project, "commit", "-m", "a plan")
    build = tmp_path / "build"
    cards.fixture(project, head(project), build, leave_out=["docs/plans", "no/such/path"])
    assert sorted(p.name for p in (build / "docs").iterdir()) == ["guide.md"]
    with pytest.raises(RuntimeError):
        cards.fixture(project, head(project), tmp_path / "other", leave_out=["../outside"])


def test_starting_files_that_give_the_held_answer_away_are_reported(cards, project, tmp_path):
    (project / "PLAN.md").write_text("End the line with an Exclamation  Mark.\n")
    git(project, "add", "-A")
    git(project, "commit", "-m", "a plan that says too much")
    folder = write_card(tmp_path, head(project))
    found = cards.prove(folder, project)
    assert any("give away" in p and "PLAN.md" in p for p in found)
    card = folder / "card.yaml"
    card.write_text(card.read_text() + "leave_out: [PLAN.md]\n")
    assert cards.prove(folder, project) == []


def test_a_fair_card_is_proven(cards, project, tmp_path):
    folder = write_card(tmp_path, head(project))
    assert cards.prove(folder, project) == []


def test_a_reference_build_that_fails_a_test_is_reported(cards, project, tmp_path):
    folder = write_card(tmp_path, head(project))
    patch = folder / "held-back" / "reference.patch"
    patch.write_text(patch.read_text().replace(' + "!"', ""))
    assert any("reference build" in p for p in cards.prove(folder, project))


def test_tests_the_starting_files_already_pass_are_reported(cards, project, tmp_path):
    folder = write_card(tmp_path, head(project))
    (folder / "held-back" / "tests" / "test_seeded_shout.py").write_text(
        "def test_ending():\n    assert True\n")
    assert any("seeded test" in p for p in cards.prove(folder, project))


def test_a_card_that_miscounts_its_tests_is_reported(cards, project, tmp_path):
    folder = write_card(tmp_path, head(project))
    card = folder / "card.yaml"
    card.write_text(card.read_text().replace("  stated: 1\n", "  stated: 3\n"))
    assert any("card says" in p for p in cards.prove(folder, project))


def test_a_build_that_breaks_the_tests_is_counted_against_the_card(cards):
    card = {"tests": {"stated": 3, "seeded": 2}}
    report = {"passed": {"stated": 1, "seeded": 0}, "total": {"stated": 1, "seeded": 1}}
    assert cards.settled(card, report) == {"passed": {"stated": 1, "seeded": 0},
                                           "total": {"stated": 3, "seeded": 2}}
    assert cards.settled(card, None)["passed"] == {"stated": 0, "seeded": 0}
