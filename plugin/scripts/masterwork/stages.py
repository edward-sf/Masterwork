"""What each stage's file must hold: the header keys its stage defines, and the parts of its body.

The contracts are code, keyed by stage id. A format composes stages; it cannot define what a stage's file
holds, as it cannot define a stage's kind.

Form only. `mw` checks that a file has the shape its stage needs, never that a command was run, a result is
true or a review is sound. No problem here repeats text from the file: each holds only a line number, a
part's label, a stage id `mw` has checked, or the keys a header may have.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Union

from . import frontmatter, plan

COMMON = ("task", "stage", "step")
CLOSING_PART = "Untrusted content noticed"
NOTES = "Notes"  # the one optional part any stage file may hold, once, anywhere among the others


@dataclass(frozen=True)
class Contract:
    """One stage's file: the header keys beyond the common ones, and the body's parts, in order."""
    extra_keys: Tuple[str, ...]
    parts: Tuple[str, ...]
    command_part: Optional[str] = None   # the part that needs an item naming the command that was run
    fail_part: Optional[str] = None      # the part that needs an item when the outcome is fail, or the screen
                                         # says flagged


CONTRACTS: Dict[str, Contract] = {
    # a build may say `built: nothing`, and `mw` decides when that claim is allowed (`production._record_change`)
    "build": Contract(("built",), ("Built", "Checked", "Left open", CLOSING_PART), command_part="Checked"),
    "test": Contract(("outcome", "changes"), ("Ran", "Results", CLOSING_PART), command_part="Ran",
                     fail_part="Results"),
    "review": Contract(("outcome", "changes"), ("Looked at", "Findings", CLOSING_PART), fail_part="Findings"),
    # the final checks, under task `package`: each check names the whole change record as `changes`
    "package-review": Contract(("outcome", "changes"),
                               ("Looked at", "Acceptance", "Findings", "Data flows", CLOSING_PART),
                               fail_part="Findings"),
    "integration": Contract((), ("Decision records", CLOSING_PART)),
    "security-screen": Contract(("changes", "screen"), ("Looked at", "Findings", CLOSING_PART), fail_part="Findings"),
    "security-review": Contract(("outcome", "changes"), ("Looked at", "Findings", "Drafts", CLOSING_PART),
                                fail_part="Findings"),
    "privacy-review": Contract(("outcome", "changes"), ("Looked at", "Requirements", "Findings", CLOSING_PART),
                               fail_part="Findings"),
}
SCREENS = ("clear", "flagged")  # what the quick security screen may say
BUILT = ("nothing",)  # what a build's `built` key may say: the one claim, that the work was already right

UNKNOWN_KEY = "line %d: unknown header key: the header of a %s file may hold only %s; remove this line"
WORK_OUTCOME = "line %d: outcome at a work stage: a build has no outcome; remove this line"
NO_CHANGES = ("the header has no changes line; add changes: followed by the hash that mw printed for this task's "
              "change record")
WRONG_CHANGES = ("line %d: changes: the hash is not the one mw recorded for this task's change record; copy the "
                 "hash from the position line mw printed when this stage began")
PROJECT_PATH = ("line %d: project folder path: this line holds the full path of the project folder; use a path "
                "from the project's top folder, or describe the output in words")
HOME_PATH = ("line %d: home folder path: this line holds the path of your home folder; describe the output in "
             "words instead of pasting it")
NO_PART = 'the %s file has no "%s" part; add a "## %s" heading'
PART_ORDER = ('line %d: this heading is not one a %s file may hold there; the parts are %s, each once and in that '
              'order, and anything else goes in one "Notes" part')
SECOND_NOTES = 'line %d: a second "Notes" part; a %s file may hold one, so put it all in the first'
EARLY_TEXT = 'line %d: only blank lines may come between the header and the first part; start the body with "## %s"'
EMPTY_PART = 'the "%s" part is empty; write what belongs there, or "- None." if nothing does'
NO_COMMAND = ('the %s part names no command; add an item that starts with "- " and puts the command that was run '
              'in backticks, then what happened')
NO_FAILURE = ('the file says outcome: fail, so the %s part needs at least one item; list what failed, each item '
              'starting with "- "')
NO_FLAG = ('the file says screen: flagged, so the %s part needs at least one item; list what was flagged, each item '
           'starting with "- "')
SCREEN_WORD = "line %d: screen: must be clear or flagged; write one of those two words"
NO_SCREEN = "the header has no screen line; add screen: clear or screen: flagged"
BUILT_WORD = "line %d: built: the one word it may hold is nothing; write built: nothing, or remove this line"


def keys(stage_id: str, kind: str) -> Tuple[str, ...]:
    """The header keys a stage's file may hold, and no others."""
    contract = CONTRACTS.get(stage_id)
    if contract is not None:
        return COMMON + contract.extra_keys
    return COMMON + (("outcome",) if kind == "check" else ())


def _listed(words: Tuple[str, ...], quote: bool = False) -> str:
    words = tuple('"%s"' % w for w in words) if quote else words
    return words[0] if len(words) == 1 else "%s and %s" % (", ".join(words[:-1]), words[-1])


def private_paths(root: Path) -> Tuple[List[str], Optional[str]]:
    """The project folder's full path, as given and as it resolves, and the home folder's, when it has one.

    Neither belongs in a stage file or in a record: a full path can carry an account name, and its presence
    is a sign that raw output was pasted in. The home folder is left out when it is `/` or cannot be found.
    """
    roots = [str(root)]
    try:
        resolved = str(root.resolve())
    except OSError:
        resolved = roots[0]
    if resolved not in roots:
        roots.append(resolved)
    home = os.path.expanduser("~")
    if not home or not os.path.isabs(home) or not home.strip("/\\"):
        home = None
    return sorted((r for r in roots if r.strip("/\\")), key=len, reverse=True), home


def holds_private_path(text: str, root: Path) -> Optional[str]:
    """Which kind of full path a text holds: "project", "home" or None."""
    roots, home = private_paths(root)
    if any(r in text for r in roots):
        return "project"
    return "home" if home and home in text else None


def _header(lines: List[str], stage_id: str, kind: str, changes: Optional[str], report: plan.Report) -> Optional[str]:
    """The header's problems, in file order: a key the stage does not define, a # anywhere, the change record.

    Returns the screen word the header holds, when it holds a valid one."""
    screen: Optional[str] = None
    allowed = keys(stage_id, kind)
    seen: Set[str] = set()
    for number, line in enumerate(lines, 2):
        if not line.strip(" \t\r"):
            continue
        top = line[0] not in " \t-#"
        key = line.partition(":")[0].strip(" \t") if top and ":" in line else None
        if line.lstrip(" \t").startswith("#"):
            pass  # a line that is only a comment has no key; it is reported below, as a #
        elif key == "outcome" and kind == "work":
            report.add(WORK_OUTCOME % number)
        elif key is None or key not in allowed or key in seen:
            report.add(UNKNOWN_KEY % (number, stage_id, _listed(allowed)))
        elif key == "changes":
            value = line.partition(":")[2].strip(" \t\r")
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if changes is None or value != changes:  # the line as written, so no reading of it can differ
                report.add(WRONG_CHANGES % number)
        elif key == "screen":
            value = line.partition(":")[2].strip(" \t\r")
            if value in SCREENS:
                screen = value
            else:
                report.add(SCREEN_WORD % number)
        elif key == "built" and line.partition(":")[2].strip(" \t\r") not in BUILT:
            report.add(BUILT_WORD % number)
        if key is not None:
            seen.add(key)
        if "#" in line:
            report.add(plan.HEADER_NUMBER_SIGN % number)
    if "changes" in allowed and "changes" not in seen:
        report.add(NO_CHANGES)
    if "screen" in allowed and "screen" not in seen:
        report.add(NO_SCREEN)
    return screen


def _private(lines: List[str], root: Path, report: plan.Report) -> None:
    roots, home = private_paths(root)
    for number, line in enumerate(lines, 1):
        rest = line
        for path in roots:
            rest = rest.replace(path, "")
        if rest != line:
            report.add(PROJECT_PATH % number)
        if home and home in rest:
            report.add(HOME_PATH % number)


@dataclass
class _Part:
    label: str
    text: bool = False       # it holds a line that is not blank
    item: bool = False       # it holds a list item
    command: bool = False    # it holds a list item with something in backticks


def _is_item(line: str) -> bool:
    indent = len(line) - len(line.lstrip(" "))
    return indent <= 3 and line[indent:indent + 2] in ("- ", "* ")


def _names_a_command(line: str) -> bool:
    start = line.find("`")
    while start != -1:
        end = line.find("`", start + 1)
        if end == -1:
            return False
        if line[start + 1:end].strip():
            return True
        start = line.find("`", end + 1)
    return False


@dataclass
class _Body:
    stage_id: str
    contract: Contract
    outcome: Optional[str]
    report: plan.Report
    flagged: bool = False    # a screen that says flagged: its Findings need an item, as a failed check's do
    named: Set[str] = field(default_factory=set)
    kept: List[str] = field(default_factory=list)
    part: Optional[_Part] = None
    began: bool = False      # a ## heading has come, in its place or not
    early: bool = False      # text before the first part was already reported
    notes: bool = False      # the Notes part has come

    def close(self) -> None:
        part, self.part = self.part, None
        if part is None:
            return
        if not part.text:
            self.report.add(EMPTY_PART % part.label)
        elif part.label == self.contract.command_part and not part.command:
            self.report.add(NO_COMMAND % part.label)
        elif part.label == self.contract.fail_part and self.outcome == "fail" and not part.item:
            self.report.add(NO_FAILURE % part.label)
        elif part.label == self.contract.fail_part and self.flagged and not part.item:
            self.report.add(NO_FLAG % part.label)

    def heading(self, number: int, text: str) -> None:
        self.close()
        self.began = True
        if text == NOTES:  # once, anywhere, and not counted for the order of the others
            if self.notes:
                self.report.add(SECOND_NOTES % (number, self.stage_id))
            else:
                self.notes = True
                self.part = _Part(NOTES)
            return
        parts = self.contract.parts
        late = text in parts and bool(self.kept) and parts.index(text) < parts.index(self.kept[-1])
        if text not in parts or text in self.named or late:
            self.report.add(PART_ORDER % (number, self.stage_id, _listed(parts, quote=True)))
        else:
            self.kept.append(text)
            self.part = _Part(text)
        if text in parts:
            self.named.add(text)

    def content(self, number: int, line: str, fenced: bool) -> None:
        if self.part is not None:
            self.part.text = True
            if not fenced and _is_item(line):
                self.part.item = True
                self.part.command = self.part.command or _names_a_command(line)
        elif not self.began and not self.early:
            self.early = True
            self.report.add(EARLY_TEXT % (number, self.contract.parts[0]))

    def end(self) -> None:
        self.close()
        for label in self.contract.parts:
            if label not in self.named:
                self.report.add(NO_PART % (self.stage_id, label, label))


class _Closing:
    """What the "Untrusted content noticed" part holds, read by the same pass as the form check."""

    def __init__(self) -> None:
        self.inside = False
        self.seen = False
        self.held: List[str] = []

    def heading(self, number: int, text: str) -> None:
        self.inside = text == CLOSING_PART
        self.seen = self.seen or self.inside

    def content(self, number: int, line: str, fenced: bool) -> None:
        if self.inside:
            self.held.append(line.strip(" \t"))

    def end(self) -> None:
        pass


def _parts(lines: List[str], first: int, body: Union["_Body", "_Closing"]) -> None:
    """One pass over the body, reading headings and fences as a Markdown reader sees them."""
    fence = None
    for number, line in enumerate(lines, first):
        if fence is not None:
            if plan._fence_closes(line, fence):
                fence = None
            body.content(number, line, True)
            continue
        if not line.strip(" \t"):
            continue
        fence = plan._fence_opens(line, strict=False)
        if fence is not None:
            body.content(number, line, True)
            continue
        heading = plan._heading(line)
        if heading is not None and heading[0] == 2:
            body.heading(number, heading[1])
        else:
            body.content(number, line, False)
    body.end()


def check(text: str, stage_id: str, kind: str, outcome: Optional[str], changes: Optional[str],
          root: Path) -> plan.Report:
    """Every problem with a stage's file, listed once: characters that do not print, the header, full paths,
    then the parts. `changes` is the hash `mw` recorded for the task's change record, or None when it has none.

    The file is one whose header was already read: it starts with a header between two --- lines.
    """
    report = plan.Report()
    for number, code in plan.hidden_characters(text):
        report.add(plan.HIDDEN % (number, code))
    raw = text.split("\n")  # the header is counted as its own reader counts it, by LF
    close = next((n for n, line in enumerate(raw[1:], 1) if line.rstrip("\r") == frontmatter.DELIM), len(raw))
    screen = _header(raw[1:close], stage_id, kind, changes, report)
    lines = plan._lines(text)
    _private(lines, root, report)
    contract = CONTRACTS.get(stage_id)
    if contract is not None:
        body_start = len(plan._lines("\n".join(raw[:close + 1]))) + 1
        _parts(lines[body_start - 1:], body_start,
               _Body(stage_id, contract, outcome, report, flagged=screen == "flagged"))
    return report


def _body_start(text: str) -> int:
    """The number of the body's first line: the one after the header's closing ---, or 1 with no header."""
    raw = text.split("\n")
    if raw[0].rstrip("\r") != frontmatter.DELIM:
        return 1
    close = next((n for n, line in enumerate(raw[1:], 1) if line.rstrip("\r") == frontmatter.DELIM), len(raw))
    return len(plan._lines("\n".join(raw[:close + 1]))) + 1


def untrusted_noticed(text: str) -> bool:
    """Whether a stage file's "Untrusted content noticed" part holds anything but exactly "- None.".

    Headings and fences are read as the form check reads them, so a heading inside a fenced block neither
    begins nor ends the part. A file with no such part counts as having noticed something: `mw` cannot tell
    that it did not. So does a file with two.
    """
    start = _body_start(text)
    found = _Closing()
    _parts(plan._lines(text)[start - 1:], start, found)
    return not found.seen or found.held != ["- None."]


def _header_word(text: str, name: str, words: Tuple[str, ...]) -> Optional[str]:
    """The word a header key holds, when it is one of `words`, or None. Read from the header only, as written."""
    for line in text.split("\n")[1:]:
        if line.rstrip("\r") == frontmatter.DELIM:
            break
        key, _, value = line.partition(":")
        if key.strip(" \t") == name and value.strip(" \t\r") in words:
            return value.strip(" \t\r")
    return None


def screen_of(text: str) -> Optional[str]:
    """The word a screen's header holds, `clear` or `flagged`, or None. Read from a file `mw` already checked."""
    return _header_word(text, "screen", SCREENS)


def built_nothing(text: str) -> bool:
    """Whether a build's file claims it changed nothing (`built: nothing`). Only a build's file can: any other
    stage's file that holds the key is refused by the form check, and is never read as the claim."""
    return _header_word(text, "stage", ("build",)) is not None and _header_word(text, "built", BUILT) is not None
