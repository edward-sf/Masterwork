"""The production plan and the shipped formats: reading and validating, never writing.

`mw` reads only the plan's frontmatter. A format is looked up only in the plugin's own formats/ folder.
No message here repeats text read from a plan: a problem names a validated task id or a position.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set

from . import GuardError, MasterworkError, frontmatter, package, project, yamlsub

PLAN_FILE = "production-plan.md"
SCHEMA_VERSION = 1
CLOSING = "closing"          # the format of the closing sequence
CLOSING_TASK = "package"     # the reserved task id it runs under
REOPEN = "reopen"
KINDS = ("work", "check", "gate")
RESERVED_STAGES = ("waiting", "done")  # the words the production record uses for a task's own state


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
class Plan:
    tasks: List[Task]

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


def unreadable(shown: str, reason: str) -> str:
    """Why a file that must be a real text file inside the project was not read."""
    return {
        "link": "%s is a symbolic link, or sits under one, or leads outside the project. Masterwork reads only "
                "real files inside the project. Replace it with a real file, then run the command again.",
        "not-regular": "%s is not a regular file. Replace it with a text file, then run the command again.",
        "too-large": "%s is larger than 256 KiB. Shorten it, or keep the detail elsewhere and refer to it, then "
                     "run the command again.",
        "not-utf8": "%s is not valid UTF-8 text. Save it as plain text, then run the command again.",
    }[reason] % shown


def _read(root: Path, slug: str) -> Optional[bytes]:
    """The plan's bytes, or None when the package has no plan."""
    file = path(root, slug)
    try:
        return project.read_bounded(root, file)
    except project.Unreadable as exc:
        if exc.reason == "missing":
            return None
        if exc.reason == "not-utf8":
            raise MasterworkError(unreadable(rel(root, file), exc.reason))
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


def _refuse(shown: str, problems: List[str]) -> None:
    count = "this problem" if len(problems) == 1 else "these %d problems" % len(problems)
    raise GuardError("%s cannot be used yet. Fix %s in %s, then run the command again:\n%s"
                     % (PLAN_FILE, count, shown, "\n".join("  - %s" % p for p in problems)))


def load(root: Path, slug: str) -> Optional[Plan]:
    """The package's plan, checked, or None when it has none. Every problem is refused in one message."""
    data = _read(root, slug)
    if data is None:
        return None
    shown = rel(root, path(root, slug))
    try:
        meta, _ = frontmatter.split(data.decode("utf-8"), shown)
    except yamlsub.YamlSubsetError as exc:
        if exc.message.startswith("missing frontmatter"):
            _refuse(shown, ["the first line of the file is not a header; the plan must start with a --- header"])
        # the parser's own message can quote the file, so only the line number is passed on
        raise MasterworkError("%s: line %d could not be read. Fix that line, then run the command again."
                              % (shown, exc.line))
    problems = _problems(meta)
    if problems:
        _refuse(shown, problems)
    return Plan([Task(t["id"], t["format"], list(t.get("depends_on") or [])) for t in meta["tasks"]])
