"""The production plan and the shipped formats: reading and validating, never writing.

`mw` reads the plan's frontmatter and checks the shape of its body: one card for each task, each with its
four parts. A format is looked up only in the plugin's own formats/ folder.

No message here repeats text read from a plan. A problem names only a task id `mw` has checked, a part
label, an item number, a line number or a code point.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from . import GuardError, MasterworkError, escalation, frontmatter, package, project, refs, yamlsub

PLAN_FILE = "production-plan.md"
SCHEMA_VERSION = 1
CLOSING = "closing"          # the format of the closing sequence
CLOSING_TASK = "package"     # the reserved task id it runs under
REOPEN = "reopen"
KINDS = ("work", "check", "gate")
RESERVED_STAGES = ("waiting", "done")  # the words the production record uses for a task's own state
PARTS = ("Task", "Needs", "Touches", "Done when")  # a card's parts, in order; the Planner's instructions match
LIST_PARTS = ("Needs", "Touches")
MAX_LISTED = 50              # how many problems are listed before the rest are only counted
PLANNER = "production-planner"
SET_ASIDE = "set-aside-plan-"  # a plan that was set aside is PLANNER/SET_ASIDE<n>.md


@dataclass
class Stage:
    id: str
    kind: str
    on_fail: Optional[str] = None


@dataclass
class Format:
    id: str
    stages: List[Stage]

    def stage(self, stage_id: str) -> Optional[Stage]:
        return next((s for s in self.stages if s.id == stage_id), None)

    def index(self, stage_id: str) -> int:
        return [s.id for s in self.stages].index(stage_id)


@dataclass
class Task:
    id: str
    format: str
    depends_on: List[str] = field(default_factory=list)


@dataclass
class Card:
    """What a task's card names. None of the card's prose is kept."""
    task: str
    needs: List[refs.Ref] = field(default_factory=list)
    touches: List[str] = field(default_factory=list)


@dataclass
class Plan:
    tasks: List[Task]
    cards: Dict[str, Card] = field(default_factory=dict)

    def task(self, task_id: str) -> Optional[Task]:
        return next((t for t in self.tasks if t.id == task_id), None)


def is_id(value: object) -> bool:
    return isinstance(value, str) and bool(re.match(package.SLUG_RE, value)) and "\n" not in value


# --- formats ---

def _format_problem(format_id: str, meta: object) -> Optional[str]:
    if not isinstance(meta, dict):
        return "it must be a mapping"
    if set(meta) != {"schema_version", "id", "stages"}:
        return "it must have exactly schema_version, id and stages"
    version = meta["schema_version"]
    if not isinstance(version, int) or isinstance(version, bool) or version != 1:
        return "schema_version must be 1"
    if meta["id"] != format_id:
        return "its id must match its file name"
    stages = meta["stages"]
    if not isinstance(stages, list) or not stages:
        return "it must list at least one stage"
    seen: List[str] = []
    for n, raw in enumerate(stages, 1):
        if not isinstance(raw, dict) or not set(raw) <= {"id", "kind", "on_fail"}:
            return "stage %d must have only id, kind and on_fail" % n
        if not is_id(raw.get("id")) or raw["id"] in RESERVED_STAGES:
            return "stage %d needs an id of lowercase letters, digits and hyphens, other than waiting or done" % n
        if raw["id"] in seen:
            return "stage %d repeats an id" % n
        if raw.get("kind") not in KINDS:
            return "stage %d needs a kind: work, check or gate" % n
        on_fail = raw.get("on_fail")
        if raw["kind"] == "work":
            if on_fail is not None:
                return "stage %d is a work stage, which cannot fail, so it takes no on_fail" % n
        elif on_fail == REOPEN:
            if format_id != CLOSING:
                return "stage %d: only the closing sequence may reopen tasks" % n
        elif on_fail not in seen:
            return "stage %d needs an on_fail that names an earlier stage" % n
        seen.append(raw["id"])
    return None


def load_format(format_id: str) -> Format:
    """A shipped format. A damaged file is an error, not a refusal: no rule of the user's was broken."""
    name = "formats/%s.yaml" % format_id

    def damaged(problem: str) -> MasterworkError:
        return MasterworkError("%s is not valid: %s. The plugin's own files may be damaged; reinstall or update "
                               "the plugin." % (name, problem))

    try:
        text = (project.FORMATS / ("%s.yaml" % format_id)).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise damaged("it cannot be read")
    try:
        meta = yamlsub.load(text, name)
    except yamlsub.YamlSubsetError as exc:
        raise damaged("line %d could not be read" % exc.line)
    problem = _format_problem(format_id, meta)
    if problem:
        raise damaged(problem)
    return Format(format_id, [Stage(s["id"], s["kind"], s.get("on_fail")) for s in meta["stages"]])


def task_formats() -> List[str]:
    """The formats a task may name: every shipped format but the closing sequence."""
    if not project.FORMATS.is_dir():
        return []
    return sorted(f.stem for f in project.FORMATS.glob("*.yaml") if f.stem != CLOSING and is_id(f.stem))


# --- the plan ---

def path(root: Path, slug: str) -> Path:
    return package.dir_for(root, slug) / PLAN_FILE


def rel(root: Path, file: Path) -> str:
    """A path as it is printed: relative to the project root, with forward slashes."""
    return file.relative_to(root).as_posix()


_UNREADABLE = {
    "link": "%s is a symbolic link, or sits under one, or leads outside the project. Masterwork reads only real files "
            "inside the project. Replace it with a real file",
    "not-regular": "%s is not a regular file. Replace it with a text file",
    "too-large": "%s is larger than 256 KiB. Shorten it, or keep the detail elsewhere and refer to it",
    "not-utf8": "%s is not valid UTF-8 text. Save it as plain text",
}
_HEADER_ALONE = "%s: line %d of the header could not be read. Fix that line"
_HEADER_LISTED = "%s, line %d of the header could not be read. Fix that line"


def unreadable(shown: str, reason: str, alone: bool = True) -> str:
    """Why a file that must be a real text file inside the project was not read. Alone, it ends with the step to
    run the command again; in a list whose first line already names the command (`alone=False`), it does not."""
    return _UNREADABLE[reason] % shown + (", then run the command again." if alone else ".")


def _read(root: Path, slug: str) -> Optional[bytes]:
    """The plan's bytes, or None when the package has no plan. A plan that cannot be read is refused: the person or
    the Planner wrote it and can fix it."""
    file = path(root, slug)
    try:
        return project.read_bounded(root, file)
    except project.Unreadable as exc:
        if exc.reason == "missing":
            return None
        raise GuardError(unreadable(rel(root, file), exc.reason))


def sha256(root: Path, slug: str) -> Optional[str]:
    """The hash of the whole plan file as it is now, or None when there is no plan."""
    data = _read(root, slug)
    return None if data is None else hashlib.sha256(data).hexdigest()


def _task_problems(tasks: list) -> List[str]:
    problems: List[str] = []
    formats = task_formats()
    every_id: Set[str] = {t["id"] for t in tasks if isinstance(t, dict) and is_id(t.get("id"))}
    earlier: List[str] = []
    for n, raw in enumerate(tasks, 1):
        if not isinstance(raw, dict):
            problems += ["task %d has no id" % n, "task %d has no format" % n]
            continue
        if not set(raw) <= {"id", "format", "depends_on"}:
            problems.append("task %d has a key that mw does not use; only id, format and depends_on are allowed" % n)
        task_id = raw.get("id")
        name = "task %d" % n
        if task_id is None:
            problems.append("task %d has no id" % n)
        elif not is_id(task_id):
            problems.append("task %d: the id must be lowercase letters, digits and hyphens, up to 49 characters, "
                            "starting with a letter or digit" % n)
        elif task_id == CLOSING_TASK:
            problems.append("the id package is reserved for the final checks; give task %d another id" % n)
        else:
            name = "task %s" % task_id
            if task_id in earlier:
                problems.append("%s appears more than once; ids must be unique" % name)
                continue
        if raw.get("format") is None:
            problems.append("task %d has no format" % n)
        elif raw["format"] not in formats:
            problems.append("%s: its format is not one that is available; the formats available are %s"
                            % (name, ", ".join(formats) or "none"))
        deps = raw.get("depends_on")
        deps = [] if deps is None else deps
        if not isinstance(deps, list) or any(not is_id(d) or d not in every_id for d in deps):
            problems.append("%s depends on something that is not a task id" % name)
        else:
            if len(set(deps)) != len(deps):
                problems.append("%s lists the same dependency more than once" % name)
            for dep in dict.fromkeys(deps):
                if dep == task_id:
                    problems.append("%s depends on itself" % name)
                elif dep not in earlier:
                    problems.append("%s depends on %s, which is not listed before it; list %s earlier in the plan"
                                    % (name, dep, dep))
        if is_id(task_id):
            earlier.append(task_id)
    return problems


def _problems(meta: dict) -> List[str]:
    problems: List[str] = []
    if not set(meta) <= {"schema_version", "tasks"}:
        problems.append("the plan has a key at the top that mw does not use; only schema_version and tasks are "
                        "allowed")
    version = meta.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version != SCHEMA_VERSION:
        problems.append("schema_version must be %d" % SCHEMA_VERSION)
    tasks = meta.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        problems.append("tasks is empty; list at least one task")
    else:
        problems += _task_problems(tasks)
    return problems


# --- the plan's body ---

_NOT_FOR_CARDS = ("production-plan.md", "decision-log.md", "package.md", "adrs", "canon")
_NOT_FOR_TASKS = (".masterwork", "masterwork", ".git")
_SECTION_CHARS = "abcdefghijklmnopqrstuvwxyz0123456789-"
_WORD_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_DIGITS = "0123456789"
_IGNORED = ""  # the part being read is one already reported, so what is under it is not checked again

_HEADING = ("line %d: %s: a ## heading must be the id of a task, a ### heading must be " + ", ".join(PARTS[:-1])
            + " or " + PARTS[-1] + " inside a card, and before the first card only a # title and plain text are "
            "allowed; change it or remove it")
_ORDER = ("task %s: the parts must be " + ", ".join(PARTS[:-1]) + " and " + PARTS[-1] + ", each once and in that "
          "order; the problem is at line %d")
_NEEDS_ITEM = ("task %s: item %d under Needs: %s: a Needs item must start with a reference in backticks to the "
               "spec, a project document, a decision record or a Role's file; write it as "
               "package:spec.md#<section>, canon:<FILE>#<section>, canon:decisions/<NNNN> or "
               "package:<role-id>/<path>; a section is lowercase letters, digits and hyphens, and a Role's file "
               "takes no section")
_NEEDS_CLOSED = ("task %s: item %d under Needs points at the plan itself, the decision log, the decision and "
                 "document drafts, the package record or a plan that was set aside, which a card may not cite; cite the spec or a "
                 "document instead")
_NEEDS_SECTION = ("task %s: item %d under Needs names a section that spec.md does not have; use the name of a ## "
                  "heading in spec.md, in lowercase with hyphens")
_NEEDS_SPEC = ("task %s: Needs lists nothing from the spec; add package:spec.md or package:spec.md#<section>, so "
               "the task can be traced to what was agreed")
_TOUCHES_ITEM = ("task %s: item %d under Touches: %s: a Touches item must start with a path inside the project, in "
                 "backticks; write it from the project's top folder, with no ~, .., colon, wildcard or backslash, "
                 "no part ending in a dot or a space, and no space just inside the backticks")
_TOUCHES_CLOSED = ("task %s: item %d under Touches is inside .masterwork/, masterwork/ or .git/, in any capitals; "
                   "a task may not change those, so name the project's own files instead")
HIDDEN = "line %d: this line has a character that does not print (U+%04X); remove it"
HEADER_NUMBER_SIGN = ("line %d: # in the header: a header line may not hold the # character (a number sign); remove "
                      "it, or put the words in the body")
_MARKUP = ("line %d: %s: this line has markup a reader would not see (an HTML tag or comment, a link, an image, a "
           "link definition or a character reference); show such text only inside a fenced block, or remove it")
_MISREAD = ("line %d: %s: this line would be read as something other than it looks (a heading underline, a block "
            "quote, three or more backticks or tildes where no fence starts, or a # straight after a list "
            "marker); reword it as plain text")
_FENCE_TEXT = ("line %d: text after a fence marker: a line that opens a fenced block may hold at most one plain "
               "word after the backticks or tildes; remove the rest")
_SPEC_UNREADABLE = {
    "missing": "is missing",
    "link": "is a symbolic link, or sits under one, or leads outside the project",
    "not-regular": "is not a regular file",
    "too-large": "is larger than 256 KiB",
    "not-utf8": "is not valid UTF-8 text",
}
_SPEC_FIX = {"missing": "write the spec first", "link": "replace it with a real file",
             "not-regular": "replace it with a text file", "too-large": "shorten it",
             "not-utf8": "save it as plain text"}
_FILE_PROBLEMS = {
    "link": "the file is a symbolic link, or sits under one, or leads outside the project; replace it with a real "
            "file",
    "not-regular": "the file is not a regular file; replace it with a text file",
    "too-large": "the file is larger than 256 KiB; shorten it",
    "not-utf8": "the file is not valid UTF-8 text; save it as plain text",
}


@dataclass
class Report:
    """What is wrong with a plan: the first MAX_LISTED problems, and how many there are in all.

    A plan that cannot be read at all, or whose header cannot be parsed, is one problem, and the report also says
    which: `unreadable` holds the reason the file was not read, `header_line` the header line that could not be
    parsed. Neither holds anything from the file."""
    problems: List[str] = field(default_factory=list)
    total: int = 0
    unreadable: Optional[str] = None
    header_line: Optional[int] = None

    def add(self, problem: str) -> None:
        self.total += 1
        if len(self.problems) < MAX_LISTED:
            self.problems.append(problem)

    def lines(self) -> List[str]:
        """The problems as they are printed: one to a line, then how many more there are."""
        lines = ["  - %s" % p for p in self.problems]
        more = self.total - len(self.problems)
        if more > 0:  # not marked as a list item, so it is not read as one more problem to fix
            lines.append("  and %d more problem%s, not listed; fix the ones above, then run the command again"
                         % (more, "" if more == 1 else "s"))
        return lines


class _HeaderUnreadable(Exception):
    def __init__(self, line: int):
        super().__init__(line)
        self.line = line


def _lines(text: str) -> List[str]:
    """The lines of a text as a Markdown reader counts them: a line ends at LF, CR LF or a lone CR."""
    lines = re.split(r"\r\n|\n|\r", text)
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _text_start(line: str) -> int:
    """Where a line's text begins, after spaces and tabs. Inside a list item a reader takes both as indentation."""
    at = 0
    while at < len(line) and line[at] in " \t":
        at += 1
    return at


def _does_not_print(char: str) -> bool:
    code = ord(char)
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:  # variation selectors
        return True
    category = unicodedata.category(char)
    if category == "Cc":
        return char not in "\t\n\r"
    return category in ("Cf", "Co", "Cs", "Zl", "Zp")


def _hidden(lines: List[str]):
    """Each character that does not print, as (line number, code point), once for each line it is on."""
    for number, line in enumerate(lines, 1):
        if line.isascii() and line.replace("\t", "").isprintable():
            continue
        seen: Set[str] = set()
        for char in line:
            if char not in seen and _does_not_print(char):
                seen.add(char)
                yield number, ord(char)


def _hidden_characters(lines: List[str], report: Report) -> None:
    """A character that does not print, anywhere in the file, named by its line and its code point."""
    for number, code in _hidden(lines):
        report.add(HIDDEN % (number, code))


def hidden_characters(text: str) -> List[Tuple[int, int]]:
    """Every character in a text that does not print, as (line number, code point). A stage file is held to
    the same rule as a plan."""
    return list(_hidden(_lines(text)))


def header_number_signs(text: str) -> List[int]:
    """The numbers of the header lines that hold a #, counted as the header's reader counts them (by LF).

    No valid value in a header needs one, and a comment there is text a person shown the body never sees.
    """
    lines = text.split("\n")
    if not lines or lines[0].rstrip("\r") != frontmatter.DELIM:
        return []
    found = []
    for number, line in enumerate(lines[1:], 2):
        if line.rstrip("\r") == frontmatter.DELIM:
            return found
        if "#" in line:
            found.append(number)
    return []  # a header that is never closed is reported as unreadable, not line by line


def _fence(line: str) -> Optional[Tuple[str, int, str]]:
    """The character, the length and the words after the marker of the fence a Markdown reader sees open here."""
    indent = _indent(line)
    rest = line[indent:]
    if indent > 3 or rest[:3] not in ("```", "~~~"):
        return None
    char = rest[0]
    run = len(rest) - len(rest.lstrip(char))
    info = rest[run:].strip(" \t")
    if char == "`" and "`" in info:
        return None
    return char, run, info


def _fence_opens(line: str, strict: bool) -> Optional[Tuple[str, int]]:
    """The character and length of the fence this line opens, or None.

    In a plan (`strict`) a fence opens only at the very start of a line, and its line holds the marker and at
    most one word. Indented, a reader may place a fence inside a list item and end it where `mw` would not;
    and nothing a reader would not be shown may ride on the line.
    """
    fence = _fence(line)
    if fence is None or (strict and (_indent(line) or fence[2].strip(_WORD_CHARS + "+-_."))):
        return None
    return fence[0], fence[1]


def _fence_closes(line: str, fence: Tuple[str, int]) -> bool:
    char, run = fence
    rest = line.lstrip(" ").rstrip(" \t")
    return _indent(line) <= 3 and len(rest) >= run and not rest.strip(char)


def _heading(line: str) -> Optional[Tuple[int, str]]:
    """The level and text of an ATX heading, as a reader sees it. Closing #s stay in the text."""
    indent = _indent(line)
    rest = line[indent:]
    if indent > 3 or not rest.startswith("#"):
        return None
    level = len(rest) - len(rest.lstrip("#"))
    after = rest[level:]
    if level > 6 or (after and after[0] not in " \t"):
        return None
    return level, after.strip(" \t")


def _after_markers(line: str, at: int) -> Tuple[int, int]:
    """How many list markers begin at `at`, each followed by a space, and where the text after them starts."""
    count, end = 0, len(line)
    while at < end:
        if line[at] in "-*+":
            after = at + 1
        elif line[at] in _DIGITS:
            after = at
            while after < end and after - at < 9 and line[after] in _DIGITS:
                after += 1
            if after >= end or line[after] not in ".)":
                break
            after += 1
        else:
            break
        text = after
        while text < end and line[text] in " \t":
            text += 1
        if text == after:
            break
        count, at = count + 1, text
    return count, at


def _has_character_reference(line: str) -> bool:
    at = line.find("&")
    while at != -1:
        if line[at + 1:at + 2] == "#" and line[at + 2:at + 3] in tuple(_DIGITS + "xX"):
            return True
        end = at + 1
        while end < len(line) and end - at <= 40 and line[end] in _WORD_CHARS:
            end += 1
        if end > at + 1 and line[end:end + 1] == ";":
            return True
        at = line.find("&", at + 1)
    return False


def _has_tag(line: str) -> bool:
    at = line.find("<")
    while at != -1:
        following = line[at + 1:at + 2]
        if following and (following in "/!?" or (following.isascii() and following.isalpha())):
            return True
        at = line.find("<", at + 1)
    return False


def _markup(line: str) -> List[str]:
    """The kinds of markup on a line that a reader would not see as written."""
    kinds = []
    if _has_tag(line):
        kinds.append("HTML tag or comment")
    if "](" in line or "![" in line:
        kinds.append("link or image")
    _, text = _after_markers(line, _text_start(line))  # a definition is read as one after a list marker too
    if line[text:text + 1] == "[" and "]:" in line:
        kinds.append("link definition")
    if _has_character_reference(line):
        kinds.append("character reference")
    return kinds


def _misread(line: str, under_text: bool) -> List[str]:
    """The ways a reader would see this line as something `mw` does not count."""
    kinds = []
    start = _text_start(line)
    rest = line[start:].rstrip(" \t")
    if under_text and rest and (not rest.strip("=") or not rest.strip("-")):
        kinds.append("heading underline")
    markers, text = _after_markers(line, start)
    if line[text:text + 1] == ">":
        kinds.append("block quote")
    # a line at the start of which a fence would open, with too much after the marker, has a problem of its own
    if ("```" in line or "~~~" in line) and (_fence(line) is None or _indent(line)):
        kinds.append("backticks or tildes")
    # indented by a tab or by more than three spaces, a heading is one only inside a list item, where `mw`
    # counts none
    deep = start > 3 or "\t" in line[:start]
    if line[text:text + 1] == "#" and (markers or (deep and _heading(line[start:]) is not None)):
        kinds.append("# after a list marker")
    return kinds


def _token(line: str, at: int) -> Optional[str]:
    """What an item holds between its first pair of backticks, when it starts with one."""
    if line[at:at + 1] != "`":
        return None
    end = line.find("`", at + 1)
    return None if end == -1 else line[at + 1:end]


def _control(text: str) -> bool:
    return any(unicodedata.category(c) == "Cc" for c in text)


class _Spec:
    """The section names of the package's spec, read once, only when a card cites one."""

    def __init__(self, root: Path, slug: str):
        self.root, self.slug = root, slug
        self.sections: Optional[Set[str]] = None
        self.problem: Optional[str] = None
        self.reported = False

    def _read(self) -> None:
        file = package.dir_for(self.root, self.slug) / "spec.md"
        try:
            text = project.read_bounded(self.root, file).decode("utf-8")
        except project.Unreadable as exc:
            self.problem = ("%s %s, so the spec sections the cards cite cannot be checked; %s"
                            % (rel(self.root, file), _SPEC_UNREADABLE[exc.reason], _SPEC_FIX[exc.reason]))
            self.sections = set()
            return
        self.sections, fence = set(), None
        for line in _lines(text):
            if fence is not None:
                fence = None if _fence_closes(line, fence) else fence
                continue
            fence = _fence_opens(line, strict=False)
            heading = None if fence else _heading(line)
            if heading is not None and heading[0] == 2:
                self.sections.add(refs.section_id(heading[1]))

    def has(self, section: str) -> Optional[bool]:
        """Whether the spec has the section; None when the spec could not be read."""
        if self.sections is None:
            self._read()
        return None if self.problem else section in self.sections


def _needs(token: Optional[str], roles: Set[str], files: Set[str]) -> Tuple[Optional[str], Optional[refs.Ref]]:
    """What is wrong with a Needs item, if anything: a rule's name, or "closed" for what a card may not cite."""
    if not token:
        return "not a reference", None
    kind, colon, rest = token.partition(":")
    if not colon:
        return "not a reference", None
    if kind not in ("package", "canon"):
        return "unknown kind of reference", None
    path, mark, section = rest.partition("#")
    if kind == "canon":
        if path == "decisions" or path.startswith("decisions/"):
            number = path[len("decisions/"):]
            if mark or len(number) != 4 or number.strip(_DIGITS):
                return "bad decision number", None
            return None, refs.Ref("canon", path)
        if path not in files or (mark and (not section or section.strip(_SECTION_CHARS))):
            return "not a reference", None
        return None, refs.Ref("canon", path, section if mark else None)
    if path == "spec.md":
        return None, refs.Ref("package", path, section if mark else None)
    role, slash, inside = path.partition("/")
    if role in _NOT_FOR_CARDS or (role == PLANNER and inside.lower().startswith(SET_ASIDE)):
        return "closed", None
    if mark:
        return "not a reference", None
    if not slash or role not in roles:
        return "unknown Role", None
    if refs.has_unsafe_part(inside) or "\\" in inside or _control(inside):
        return "bad path part", None
    return None, refs.Ref("package", path)


def _touches(token: Optional[str]) -> Optional[str]:
    """What is wrong with a Touches item, if anything: a rule's name, or "closed" for Masterwork's and git's."""
    if not token:
        return "not a project path"
    if token != token.strip():
        return "space inside the backticks"
    if any(c in token for c in "\\:*?[]~") or _control(token):
        return "character not allowed"
    if token.startswith("/"):
        return "not a project path"
    parts = (token[:-1] if token.endswith("/") else token).split("/")
    if any(part in ("", ".", "..") or part[-1] in ". " for part in parts):
        return "bad path part"
    if parts[0].lower() in _NOT_FOR_TASKS:
        return "closed"
    return None


@dataclass
class _Reading:
    """A card as it is being read."""
    card: Card
    named: Set[str] = field(default_factory=set)      # every part label a heading in the card gave
    kept: List[str] = field(default_factory=list)     # the parts that came once and in order
    part: Optional[str] = None                        # the part being read; None before the first one
    text: Set[str] = field(default_factory=set)       # the parts that hold some text
    items: Dict[str, int] = field(default_factory=dict)
    cites_spec: bool = False
    early: bool = False                               # text before the first part was already reported


def _item(reading: _Reading, line: str, at: int, spec: _Spec, roles: Set[str], files: Set[str],
          report: Report) -> None:
    task, part = reading.card.task, reading.part
    number = reading.items[part] = reading.items.get(part, 0) + 1
    token = _token(line, at)
    if part == "Touches":
        problem = _touches(token)
        if problem == "closed":
            report.add(_TOUCHES_CLOSED % (task, number))
        elif problem:
            report.add(_TOUCHES_ITEM % (task, number, problem))
        else:
            reading.card.touches.append(token)
        return
    problem, ref = _needs(token, roles, files)
    if problem == "closed":
        report.add(_NEEDS_CLOSED % (task, number))
    elif problem:
        report.add(_NEEDS_ITEM % (task, number, problem))
    if ref is None:
        return
    if (ref.kind, ref.path) == ("package", "spec.md"):
        reading.cites_spec = True
        if ref.section is not None:
            known = bool(ref.section) and spec.has(ref.section)
            if spec.problem:
                if not spec.reported:
                    spec.reported = True
                    report.add(spec.problem)
                return
            if not known:
                report.add(_NEEDS_SECTION % (task, number))
                return
    reading.card.needs.append(ref)


def _content(reading: Optional[_Reading], number: int, line: str, fenced: bool, spec: _Spec, roles: Set[str],
             files: Set[str], report: Report) -> None:
    """A line that is not a card's or a part's heading: where it falls in the card, and whether it may."""
    if reading is None or reading.part == _IGNORED:
        return
    task = reading.card.task
    if reading.part is None:
        if not reading.early:
            reading.early = True
            report.add("task %s, line %d: only blank lines may come between a card's heading and its first part; "
                       "start the card with \"### %s\"" % (task, number, PARTS[0]))
        return
    if reading.part not in LIST_PARTS:
        reading.text.add(reading.part)
        return
    indent = _indent(line)
    if fenced or indent > 3 or line[indent:indent + 2] not in ("- ", "* "):
        report.add("task %s, line %d: under %s every line must be one list item that starts with \"- \" and fits "
                   "on one line; this one is not" % (task, number, reading.part))
        return
    at = indent + 2
    while line[at:at + 1] in (" ", "\t"):
        at += 1
    _item(reading, line, at, spec, roles, files, report)


def _close(reading: Optional[_Reading], cards: Dict[str, Card], report: Report) -> None:
    """A card has ended: say which parts it lacks, and keep what it names."""
    if reading is None:
        return
    task = reading.card.task
    for part in PARTS:
        if part not in reading.named:
            report.add("task %s has no %s part; add a \"### %s\" heading to its card" % (task, part, part))
        elif part not in reading.kept:
            continue
        elif part in LIST_PARTS:
            if not reading.items.get(part):
                report.add("task %s: the %s part has no items; list at least one, each starting with \"- \""
                           % (task, part))
        elif part not in reading.text:
            report.add("task %s: the %s part has no text; write it" % (task, part))
    if reading.items.get("Needs") and not reading.cites_spec:
        report.add(_NEEDS_SPEC % task)
    cards[task] = reading.card


def _citable_roles() -> Set[str]:
    """The Roles whose own files a card may cite.

    Not the Facilitator, and not a Factory Role that works a stage: its files are written after the plan was
    agreed, so nobody agreed them. A Workshop Role that also works one closing stage (the Privacy Engineer) is
    still citable: its review was written in shaping.
    """
    return {rid for rid, entry in escalation.load_roster().items() if rid != escalation.FACILITATOR
            and not (entry.get("half") != "workshop"
                     and any(item.startswith("package:factory/") for item in entry.get("artifacts", [])))}


def _body(root: Path, slug: str, lines: List[str], first: int, ids: List[str], report: Report) -> Dict[str, Card]:
    """Check the body, one pass over its lines, reading headings and fences as a Markdown reader sees them."""
    order = {task: n for n, task in enumerate(ids)}
    roles = _citable_roles()
    files = {entry.file for entry in escalation.template_index()}
    spec = _Spec(root, slug)
    cards: Dict[str, Card] = {}
    found: Set[str] = set()
    reading: Optional[_Reading] = None
    began, latest, under_text = False, -1, False
    fence: Optional[Tuple[str, int]] = None
    for number, line in enumerate(lines, first):
        if fence is not None:  # inside a fence nothing is a heading, and nothing is markup
            if _fence_closes(line, fence):
                fence = None
            _content(reading, number, line, True, spec, roles, files, report)
            under_text = False
            continue
        if not line.strip(" \t"):
            under_text = False
            continue
        fence = _fence_opens(line, strict=True)
        if fence is not None:
            _content(reading, number, line, True, spec, roles, files, report)
            under_text = False
            continue
        for kind in _misread(line, under_text):
            report.add(_MISREAD % (number, kind))
        if _fence(line) is not None and not _indent(line):  # a fence for a reader, with words they are not shown
            report.add(_FENCE_TEXT % number)
        for kind in _markup(line):
            report.add(_MARKUP % (number, kind))
        heading = _heading(line)
        if heading is None or heading[0] > 3:
            under_text = True
            if began:
                _content(reading, number, line, False, spec, roles, files, report)
            continue
        under_text = False
        level, text = heading
        if level == 1:
            if began:  # it would end the card for a reader, so nothing under it would belong to a part
                report.add(_HEADING % (number, "# heading after the first card"))
                if reading is not None:
                    reading.part = _IGNORED
        elif level == 2:
            _close(reading, cards, report)
            began, reading = True, None
            if text not in order:
                report.add(_HEADING % (number, "heading is not a task id"))
            elif text in found:
                report.add("task %s has more than one card (the extra one starts at line %d); keep one"
                           % (text, number))
            else:
                found.add(text)
                if order[text] < latest:
                    report.add("task %s: its card (line %d) is out of order; put the cards in the same order as "
                               "the tasks in the plan" % (text, number))
                latest = max(latest, order[text])
                reading = _Reading(Card(text))
        elif not began:
            report.add(_HEADING % (number, "heading before the first card"))
        elif reading is not None:
            if text not in PARTS:
                report.add(_HEADING % (number, "heading is not a part"))
                reading.part = _IGNORED
                continue
            late = bool(reading.kept) and PARTS.index(text) < PARTS.index(reading.kept[-1])
            if text in reading.named or late:
                report.add(_ORDER % (reading.card.task, number))
                reading.part = _IGNORED
            else:
                reading.kept.append(text)
                reading.part = text
            reading.named.add(text)
    _close(reading, cards, report)
    return cards


def _card_ids(meta: dict) -> List[str]:
    """The task ids a card may be headed with: those the header's own checks accept, each once, in order."""
    tasks = meta.get("tasks")
    ids = [t.get("id") for t in tasks if isinstance(t, dict)] if isinstance(tasks, list) else []
    return list(dict.fromkeys(i for i in ids if is_id(i) and i != CLOSING_TASK))


def _check(root: Path, slug: str, text: str) -> Tuple[Report, Optional[Plan]]:
    """Every problem with the plan, in this order: characters that do not print, the header, the body."""
    shown = rel(root, path(root, slug))
    report = Report()
    _hidden_characters(_lines(text), report)
    for number in header_number_signs(text):
        report.add(HEADER_NUMBER_SIGN % number)
    try:
        meta, body = frontmatter.split(text, shown)
    except yamlsub.YamlSubsetError as exc:
        if exc.message.startswith("missing frontmatter"):
            report.add("the first line of the file is not a header; the plan must start with a --- header")
            return report, None
        raise _HeaderUnreadable(exc.line)  # the parser's own message can quote the file, so only the line is kept
    for problem in _problems(meta):
        report.add(problem)
    ids = _card_ids(meta)
    lines = _lines(body)
    first = len(_lines(text[:len(text) - len(body)])) + 1
    in_body = Report()
    cards = _body(root, slug, lines, first, ids, in_body)
    for task in ids:  # a task with no card has no place in the file, so these come before the rest of the body's
        if task not in cards:
            report.add("task %s has no card; add a section headed \"## %s\" for it" % (task, task))
    for problem in in_body.problems:
        report.add(problem)
    report.total += in_body.total - len(in_body.problems)
    if report.total:
        return report, None
    return report, Plan([Task(t["id"], t["format"], list(t.get("depends_on") or [])) for t in meta["tasks"]], cards)


def card_text(root: Path, slug: str, task: str) -> str:
    """One task's card exactly as the plan holds it: from its heading up to the next card's, or the end.

    Nothing of the header, the overview or another card is in it. Read the way the plan's body is checked,
    so a heading inside a fenced block ends nothing.
    """
    missing = MasterworkError("the production plan of package %s has no card for that task" % slug)
    data = _read(root, slug)
    if data is None or not is_id(task):
        raise missing
    try:
        _, body = frontmatter.split(data.decode("utf-8"), PLAN_FILE)
    except yamlsub.YamlSubsetError:
        raise missing
    pieces = re.split(r"(\r\n|\n|\r)", body)  # a line, its ending, a line, its ending, ...
    lines, endings = pieces[0::2], pieces[1::2] + [""]
    start, end = None, len(lines)
    fence: Optional[Tuple[str, int]] = None
    for number, line in enumerate(lines):
        if fence is not None:
            fence = None if _fence_closes(line, fence) else fence
            continue
        fence = _fence_opens(line, strict=True)
        heading = None if fence else _heading(line)
        if heading is None or heading[0] != 2:
            continue
        if start is not None:
            end = number
            break
        if heading[1] == task:
            start = number
    if start is None:
        raise missing
    return "".join(line + ending for line, ending in zip(lines[start:end], endings[start:end]))


def _examine(root: Path, slug: str) -> Tuple[Report, Optional[Plan]]:
    """Every problem with the package's plan, and the plan when it has none. No plan gives an empty report."""
    report = Report()
    try:
        data = project.read_bounded(root, path(root, slug))
    except project.Unreadable as exc:
        if exc.reason != "missing":
            report.unreadable = exc.reason
            report.add(_FILE_PROBLEMS[exc.reason])
        return report, None
    try:
        return _check(root, slug, data.decode("utf-8"))
    except _HeaderUnreadable as exc:  # the parser's own message can quote the file, so only the line is kept
        report.header_line = exc.line
        report.add("line %d of the header could not be read; fix that line" % exc.line)
        return report, None


def examine(root: Path, slug: str) -> Report:
    """What is wrong with the package's plan, without refusing. A plan that cannot be read is one problem."""
    return _examine(root, slug)[0]


def problems(root: Path, slug: str) -> List[str]:
    """The problems `load` would refuse with, at most MAX_LISTED of them; empty when the plan can be used."""
    return examine(root, slug).problems


def listed(shown: str, report: Report) -> List[str]:
    """The report's problems as items of a longer list whose first line names the command to run again: each
    begins with the plan's path, so it stands alone among other problems. At most MAX_LISTED; the rest are only
    counted, by `report.total`."""
    if report.unreadable is not None:
        return [unreadable(shown, report.unreadable, alone=False)]
    if report.header_line is not None:
        return [_HEADER_LISTED % (shown, report.header_line) + "."]
    return ["%s, %s" % (shown, problem) for problem in report.problems]


def _refuse(shown: str, report: Report) -> None:
    if report.unreadable is not None:
        raise GuardError(unreadable(shown, report.unreadable))
    if report.header_line is not None:
        raise GuardError(_HEADER_ALONE % (shown, report.header_line) + ", then run the command again.")
    count = "this problem" if report.total == 1 else "these %d problems" % report.total
    raise GuardError("%s cannot be used yet. Fix %s in %s, then run the command again:\n%s"
                     % (PLAN_FILE, count, shown, "\n".join(report.lines())))


def load(root: Path, slug: str) -> Optional[Plan]:
    """The package's plan, checked, or None when it has none: `examine`, then one refusal that lists every
    problem at once, so the two can never disagree."""
    report, found = _examine(root, slug)
    if report.total:
        _refuse(rel(root, path(root, slug)), report)
    return found
