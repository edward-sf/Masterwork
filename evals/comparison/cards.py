#!/usr/bin/env python3
"""The shaping comparison's change cards: check them, and prove that a card's tests are fair.

Usage: python3 evals/comparison/cards.py check
       python3 evals/comparison/cards.py prove <change> --project <path to a checkout of its project>

A change is a folder under changes/, set out in PROTOCOL.md under "The change set":

    card.yaml                    the project, the commit, the request, and how to run the tests;
                                 `leave_out` lists paths a build starts without
    answers.yaml                 the answer sheet for the stand-in
    held-back/tests/             test_stated_*.py and test_seeded_*.py, run with pytest
    held-back/reference.patch    a build that passes every test

`check` reads every card and says what is missing. `prove` copies the project's files at the card's
commit, runs the held-back tests on them, applies the reference build and runs them again: the
starting files must fail a test and must not give a held answer away, and the reference build must
pass every test. It only reads the
project's checkout. No model is called. Exit codes: 0 fine, 1 a problem was found, 2 cannot run.
"""
from __future__ import annotations

import argparse
import io
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional

COMPARISON = Path(__file__).resolve().parent
CHANGES = COMPARISON / "changes"
sys.path.insert(0, str(COMPARISON.parent.parent / "plugin" / "scripts"))
from masterwork import yamlsub  # noqa: E402

KINDS = ("stated", "seeded")
TESTS_FOLDER = "held_back_tests"  # where the held-back tests sit inside a build while they run
_COMMIT = re.compile(r"[0-9a-f]{40}\Z")
SETUP_TIMEOUT = 1800
TEST_TIMEOUT = 900


def _strings(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(item, str) for item in value)


def load(folder: Path) -> dict:
    """The card, with the answer sheet's items under `answers`. Raises if either file cannot be read."""
    card = yamlsub.load((folder / "card.yaml").read_text(encoding="utf-8"), "card.yaml")
    sheet = yamlsub.load((folder / "answers.yaml").read_text(encoding="utf-8"), "answers.yaml")
    if not isinstance(card, dict) or not isinstance(sheet, dict):
        raise ValueError("card.yaml and answers.yaml must each hold a mapping")
    card["answers"] = sheet.get("items") or []
    return card


def _step_problems(step, name: str) -> List[str]:
    if not isinstance(step, dict) or not isinstance(step.get("cwd"), str) or not _strings(step.get("command")):
        return ["%s needs a cwd and a command list" % name]
    return []


def problems(folder: Path) -> List[str]:
    """What a card is missing. An empty list means it is complete; `prove` says whether it is fair."""
    try:
        card = load(folder)
    except Exception as exc:  # unreadable is a finding, not a crash
        return ["cannot be read: %s" % exc]
    found = []
    if card.get("schema_version") != 1:
        found.append("schema_version must be 1")
    if card.get("id") != folder.name:
        found.append("id must be the folder's name")
    if not isinstance(card.get("project"), str) or not card.get("project"):
        found.append("project must be a name")
    if not isinstance(card.get("commit"), str) or not _COMMIT.match(card["commit"]):
        found.append("commit must be a full 40-character commit id")
    request = card.get("request")
    if not isinstance(request, str) or not request.strip():
        found.append("request must be the words the session is given")
        request = ""
    seeded = card.get("seeded")
    if not isinstance(seeded, bool):
        found.append("seeded must be true or false")
    has_omission = isinstance(card.get("omission"), str) and bool(card["omission"].strip())
    if seeded is True and not has_omission:
        found.append("a seeded card needs an omission: what was left out of the request")
    if seeded is False and "omission" in card:
        found.append("an omission on a card that is not seeded")
    leave_out = card.get("leave_out", [])
    if not isinstance(leave_out, list) or not all(isinstance(path, str) and path for path in leave_out):
        found.append("leave_out must be a list of paths")
    setup = card.get("setup")
    if not isinstance(setup, list):
        found.append("setup must be a list of steps")
    else:
        for index, step in enumerate(setup, 1):
            found.extend(_step_problems(step, "setup step %d" % index))
    tests = card.get("tests")
    if not isinstance(tests, dict) or not all(isinstance(tests.get(kind), int) for kind in KINDS) \
            or tests["stated"] < 1 or tests["seeded"] < 0:
        found.append("tests must count the stated and the seeded tests")
    elif seeded is True and tests["seeded"] < 1:
        found.append("a seeded card must count a seeded test")
    elif seeded is False and tests["seeded"] > 0:
        found.append("seeded tests counted on a card that is not seeded")
    test = card.get("test")
    found.extend(_step_problems(test, "test"))
    if isinstance(test, dict) and _strings(test.get("command")):
        for mark in ("{tests}", "{report}"):
            if mark not in test["command"]:
                found.append("the test command must name %s" % mark)

    held = []
    answers = card["answers"]
    if not isinstance(answers, list):
        found.append("answers.yaml needs a list of items")
        answers = []
    for index, item in enumerate(answers, 1):
        if not isinstance(item, dict) or not all(isinstance(item.get(key), str) and item.get(key)
                                                 for key in ("id", "about", "answer")):
            found.append("answer %d needs an id, what it is about, and the answer" % index)
            continue
        if not isinstance(item.get("held"), bool):
            found.append("answer %s must say whether it is held" % item["id"])
        elif item["held"]:
            held.append(item)
            if not _strings(item.get("markers")):
                found.append("held answer %s needs markers: words that give it away in a reply" % item["id"])
            if not _strings(item.get("giveaways")):
                found.append("held answer %s needs giveaways: phrases the starting files must not hold"
                             % item["id"])
    for item in held:
        for marker in item.get("markers") or []:
            if isinstance(marker, str) and marker.lower() in request.lower():
                found.append("the request gives away the held answer %s: it says %r" % (item["id"], marker))
    if seeded is True and not held:
        found.append("a seeded card needs a held answer")
    if seeded is False and held:
        found.append("a held answer on a card that is not seeded")

    tests = folder / "held-back" / "tests"
    if not list(tests.glob("test_stated_*.py")):
        found.append("held-back/tests needs a test_stated_*.py file")
    seeded_tests = list(tests.glob("test_seeded_*.py"))
    if seeded is True and not seeded_tests:
        found.append("a seeded card needs a test_seeded_*.py file")
    if seeded is False and seeded_tests:
        found.append("a test_seeded_*.py file on a card that is not seeded")
    if not (folder / "held-back" / "reference.patch").is_file():
        found.append("held-back/reference.patch is missing")
    return found


def counts(junit: str) -> dict:
    """A pytest JUnit report as passed and total, for the stated and the seeded tests.

    A test's kind comes from its file's name. A skipped test is not a passed one. A test from a file
    of neither kind raises ValueError: every held-back test must be one or the other.
    """
    result: Dict[str, Dict[str, int]] = {"passed": dict.fromkeys(KINDS, 0), "total": dict.fromkeys(KINDS, 0)}
    for case in ET.fromstring(junit).iter("testcase"):
        where = "%s %s" % (case.get("classname", ""), case.get("file", ""))
        kind = next((k for k in KINDS if "test_%s_" % k in where), None)
        if kind is None:
            raise ValueError("a test that is neither stated nor seeded: %s" % where.strip())
        result["total"][kind] += 1
        if not any(child.tag in ("failure", "error", "skipped") for child in case):
            result["passed"][kind] += 1
    return result


def settled(card: dict, report: Optional[dict]) -> dict:
    """A test run's counts with the card's totals: a test that did not run did not pass.

    A build that breaks an import leaves a report with fewer tests than the card has, or none.
    """
    total = {kind: card["tests"][kind] for kind in KINDS}
    passed = {kind: min(report["passed"][kind], total[kind]) if report else 0 for kind in KINDS}
    return {"passed": passed, "total": total}


def fixture(project: Path, commit: str, dest: Path, leave_out: Optional[List[str]] = None) -> None:
    """Copy the project's files at `commit` into `dest`, with none of its history. Only reads git.

    Each path in `leave_out` is then removed from the copy. A path the commit does not have is ignored.
    """
    proc = subprocess.run(["git", "--no-optional-locks", "archive", "--format=tar", commit],
                          cwd=str(project), capture_output=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError("could not read commit %s: %s" % (commit[:12], proc.stderr.decode(errors="replace").strip()))
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as archive:
        archive.extractall(str(dest))  # the project's own committed files
    root = dest.resolve()
    for name in leave_out or []:
        target = (dest / name).resolve()
        if root not in target.parents:
            raise RuntimeError("leave_out may only name paths inside the project: %s" % name)
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()


def _plain(text: str) -> str:
    return " ".join(text.lower().split())


def giveaways(card: dict, build: Path, limit: int = 5) -> List[str]:
    """A problem for each held answer that the starting files give away, naming up to `limit` files.

    A phrase is looked for in any case and with any spacing, in every file that reads as text.
    """
    wanted = [(item["id"], _plain(phrase)) for item in card["answers"] if item.get("held")
              for phrase in item.get("giveaways") or []]
    hits: Dict[str, List[str]] = {}
    for path in sorted(p for p in build.rglob("*") if p.is_file() and not p.is_symlink()):
        if not wanted or path.stat().st_size > 2_000_000:
            continue
        try:
            text = _plain(path.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, OSError):
            continue
        for item, phrase in wanted:
            if phrase in text and path.relative_to(build).as_posix() not in hits.setdefault(item, []):
                hits[item].append(path.relative_to(build).as_posix())
    return ["the starting files give away the held answer %s: %s%s"
            % (item, ", ".join(files[:limit]), " and %d more" % (len(files) - limit) if len(files) > limit else "")
            for item, files in hits.items() if files]


def _run(command: List[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL)


def set_up(card: dict, build: Path) -> None:
    """Run the card's setup steps in a build. Raises if one fails."""
    for step in card["setup"]:
        proc = _run(step["command"], build / step["cwd"], SETUP_TIMEOUT)
        if proc.returncode != 0:
            raise RuntimeError("setup failed: %s\n%s" % (" ".join(step["command"]), proc.stderr[-2000:]))


def run_tests(folder: Path, card: dict, build: Path) -> dict:
    """Copy the held-back tests into a build, run them, and count the result. They are removed after."""
    cwd = build / card["test"]["cwd"]
    tests = cwd / TESTS_FOLDER
    if tests.exists():
        shutil.rmtree(tests)
    shutil.copytree(folder / "held-back" / "tests", tests)
    with tempfile.TemporaryDirectory(prefix="mw-comparison-report-") as scratch:
        report = Path(scratch) / "report.xml"
        command = [part.replace("{tests}", str(tests)).replace("{report}", str(report))
                   for part in card["test"]["command"]]
        try:
            proc = _run(command, cwd, TEST_TIMEOUT)
            if not report.is_file():
                raise RuntimeError("the tests wrote no report (exit %s):\n%s"
                                   % (proc.returncode, (proc.stdout + proc.stderr)[-2000:]))
            return counts(report.read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(tests, ignore_errors=True)


def apply_reference(folder: Path, build: Path) -> None:
    proc = _run(["git", "apply", "--whitespace=nowarn", str(folder / "held-back" / "reference.patch")],
                build, 120)
    if proc.returncode != 0:
        raise RuntimeError("the reference build does not apply: %s" % proc.stderr.strip())


def _summary(result: dict) -> str:
    return ", ".join("%d of %d %s" % (result["passed"][kind], result["total"][kind], kind) for kind in KINDS)


def prove(folder: Path, project: Path, say=lambda line: None) -> List[str]:
    """Why a card is not fair, or an empty list.

    The starting files must fail at least one test, and at least one seeded test on a seeded card,
    and must hold none of a held answer's giveaways. The reference build must pass every test.
    """
    found = problems(folder)
    if found:
        return found
    card = load(folder)
    with tempfile.TemporaryDirectory(prefix="mw-comparison-prove-") as scratch:
        build = Path(scratch) / "build"
        try:
            fixture(project, card["commit"], build, card.get("leave_out"))
            found.extend(giveaways(card, build))
            set_up(card, build)
            before = run_tests(folder, card, build)
            say("starting files: " + _summary(before))
            apply_reference(folder, build)
            after = run_tests(folder, card, build)
            say("reference build: " + _summary(after))
        except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
            return [str(exc)]
    if before["passed"] == before["total"]:
        found.append("the starting files already pass every test")
    if card["seeded"] and before["passed"]["seeded"] == before["total"]["seeded"]:
        found.append("the starting files already pass every seeded test")
    if after["passed"] != after["total"]:
        found.append("the reference build fails a test: " + _summary(after))
    if after["total"] != {kind: card["tests"][kind] for kind in KINDS}:
        found.append("the card says %d stated and %d seeded tests, and the reference build ran %s"
                     % (card["tests"]["stated"], card["tests"]["seeded"], _summary(after)))
    return found


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="cards.py", description="Check and prove the comparison's change cards")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check", help="say what each card is missing")
    proving = sub.add_parser("prove", help="run a card's tests on its starting files and its reference build")
    proving.add_argument("change")
    proving.add_argument("--project", type=Path, required=True, help="a checkout of the card's project")
    args = parser.parse_args(argv)
    if args.action == "check":
        folders = sorted(p.parent for p in CHANGES.glob("*/card.yaml"))
        bad = 0
        for folder in folders:
            found = problems(folder)
            bad += bool(found)
            print("%s: %s" % (folder.name, "complete" if not found else "; ".join(found)))
        print("%d cards, %d with problems" % (len(folders), bad))
        return 1 if bad else 0
    folder = CHANGES / args.change
    if not (folder / "card.yaml").is_file():
        print("no card named %r" % args.change, file=sys.stderr)
        return 2
    if not args.project.is_dir():
        print("no project folder at the path given", file=sys.stderr)
        return 2
    found = prove(folder, args.project, say=print)
    for line in found:
        print("problem: %s" % line)
    print("%s: %s" % (args.change, "proven" if not found else "not proven"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
