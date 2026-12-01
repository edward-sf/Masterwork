"""What a build changed, worked out by `mw` itself, with or without git.

`mw` records the files a task's card lists (its Touches) when the task begins and again when its build is
passed, and what differs between the two is the change. A record holds paths, kinds and hashes, never a
file's contents, and never a copy of any file.

Two more looks are taken at the same two moments, so that a build which changed something its card does
not list can be stopped: a fixed list of agent settings files, with or without git; and, where the project
uses git, the files git lists as changed. The look through git is a check on changes nobody hid, not a
barrier: it relies on what git reports.

Nothing is read through a link, nothing that is not a regular file is opened, and nothing outside the
project is opened at all. No function here refuses: a look that could not be finished says so in its
`problem`, and the command that needs it decides what to tell the person.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from . import GitError, gitops, plan, project, stages

SCHEMA_VERSION = 1
# Folders that running a project's tests writes into. They are left out wherever they are met.
SKIPPED = (".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".venv", "node_modules")
# Agent and tool settings, at the top of the project. A change here reaches further than any other file's,
# and a project's own local settings file is commonly one git ignores.
WATCHED = (".claude/", ".mcp.json", "CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")
WATCHED_SKIPPED = (".claude/worktrees",)  # whole checkouts of the project, not settings
WORKFILES = ".masterwork"                 # Masterwork's own folder: never part of the project's change
MAX_ENTRIES = 1000
MAX_BYTES = 256 * 1024 * 1024
WATCHED_MAX_BYTES = 64 * 1024 * 1024
MAX_STATUS = 10000
MAX_RECORD = 16 * 1024 * 1024  # a record `mw` wrote itself; far above what the caps let one hold
CHUNK = 1024 * 1024
UNNAMED = "name-sha256:"       # stands in a record for a name that may not be written there
LISTED, ABSENT, OTHER = "listed", "absent", "other"
UNREAD = "unread"              # a file git lists that was not hashed, because the byte cap had been reached
GIT_STATUS = ("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")


@dataclass
class Look:
    """One look at a set of files: each path, relative to the project, with what it held.

    A value is `sha256:<hex>` for a regular file, `link:<sha256 of where it points>` for a link, which is
    never followed, and `other` for anything else, which is never opened.
    """
    entries: Dict[str, str] = field(default_factory=dict)
    problem: Optional[str] = None                          # why the look is not complete; None when it is
    unrecorded: List[str] = field(default_factory=list)    # names that may not be written to a record
    private: int = 0                                       # names holding the project's or the home folder's path
    git: bool = False                                      # for the look through git: whether there was git

    @property
    def complete(self) -> bool:
        return self.problem is None

    def stop(self, problem: str) -> None:
        self.problem = self.problem or problem

    def as_record(self) -> dict:
        return {"complete": self.complete, "problem": self.problem, "entries": self.entries}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dumps(record: dict) -> bytes:
    """A record as it is written: JSON, keys in order, ASCII only, so any file name survives and none hides."""
    return (json.dumps(record, indent=1, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def tree_sha256(entries: Dict[str, str]) -> str:
    """One hash for a whole look, whatever order its paths were met in."""
    return digest(json.dumps(entries, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii"))


def name_is_safe(name: str) -> bool:
    """Whether a path may be written to a record as it is: every character prints, and none is a backslash.

    A name that is not UTF-8 reaches Python holding characters that do not print, so it is not safe either.
    """
    return "\\" not in name and not any(plan._does_not_print(char) for char in name)


def _spelling(root: Path, rel: str) -> str:
    """A path as it is spelled on disk, where the file system takes another spelling for the same file.

    So a file a card names in one spelling and a folder walk meets in another is counted once.
    """
    folder, found = str(root), []
    for part in rel.split("/"):
        try:
            names = os.listdir(folder)
        except OSError:
            names = []
        if part not in names:
            alike = [name for name in names if name.casefold() == part.casefold()]
            if len(alike) == 1:
                part = alike[0]
        found.append(part)
        folder = os.path.join(folder, part)
    return "/".join(found)


def scope(root: Path, touches: Sequence[str]) -> List[str]:
    """A card's Touches as paths to compare with: each as spelled on disk, a folder without its closing slash."""
    return [_spelling(root, item[:-1] if item.endswith("/") else item) for item in touches]


def under(path: str, items: Sequence[str]) -> bool:
    """Whether a path is one of the items, or inside one of them."""
    return any(path == item or path.startswith(item + "/") for item in items)


class _Reader:
    """Hashes files for one look, up to its caps."""

    def __init__(self, root: Path, look: Look, max_entries: int, max_bytes: int, skipped: Sequence[str]):
        self.root, self.look, self.skipped = root, look, tuple(skipped)
        self.entries_left, self.bytes_left = max_entries, max_bytes
        self.private_roots, self.home = stages.private_paths(root)

    def is_private(self, rel: str) -> bool:
        return any(path in rel for path in self.private_roots) or bool(self.home and self.home in rel)

    def record(self, rel: str, value: Optional[str]) -> None:
        if value is None:  # the byte cap was reached while reading it, so the look cannot be finished
            self.look.stop("bytes")
            return
        if self.is_private(rel):  # first: such a name is only counted, whatever else is wrong with it
            self.look.private += 1
            self.look.stop("private")
        elif not name_is_safe(rel):
            self.look.unrecorded.append(rel)
            self.look.stop("names")
        elif self.entries_left <= 0:
            self.look.stop("entries")
        else:
            self.entries_left -= 1
            self.look.entries[rel] = value

    def file(self, path: str) -> Optional[str]:
        """The hash of a regular file's contents, read in pieces; None once the byte cap is passed."""
        sha = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                while True:
                    piece = f.read(CHUNK)
                    if not piece:
                        break
                    self.bytes_left -= len(piece)
                    if self.bytes_left < 0:
                        return None  # the caller decides what passing the cap means for its look
                    sha.update(piece)
        except OSError:
            return OTHER
        return "sha256:%s" % sha.hexdigest()

    @staticmethod
    def link(path: str) -> str:
        try:
            return "link:%s" % digest(os.fsencode(os.readlink(path)))
        except OSError:
            return OTHER

    def visit(self, rel: str) -> None:
        """One item of a card's Touches: a file, a folder with everything under it, or nothing yet."""
        path = self.root / rel
        link = project.symlink_on_path(self.root, path)
        if link is not None:  # the item is a link, or sits under one: noted, and never walked
            self.record(rel, self.link(str(link)))
            return
        try:
            mode = os.lstat(str(path)).st_mode
        except OSError:
            return  # not there: no entry
        if stat.S_ISDIR(mode):
            self.walk(rel)
        elif stat.S_ISREG(mode):
            self.record(rel, self.file(str(path)))
        else:
            self.record(rel, OTHER)

    def walk(self, rel: str) -> None:
        try:
            with os.scandir(str(self.root / rel)) as found:
                entries = sorted(found, key=lambda entry: entry.name)
        except OSError:
            return
        for entry in entries:
            if not self.look.complete and self.look.problem in ("entries", "bytes"):
                return
            child = "%s/%s" % (rel, entry.name)
            if entry.name in SKIPPED or child in self.skipped:
                continue
            if entry.is_symlink():
                self.record(child, self.link(entry.path))
            elif entry.is_dir(follow_symlinks=False):
                self.walk(child)
            elif entry.is_file(follow_symlinks=False):
                self.record(child, self.file(entry.path))
            else:
                self.record(child, OTHER)


def look(root: Path, touches: Sequence[str], max_entries: Optional[int] = None, max_bytes: Optional[int] = None,
         skipped: Sequence[str] = ()) -> Look:
    """What is under a card's Touches now, up to the caps (MAX_ENTRIES and MAX_BYTES unless others are given)."""
    found = Look()
    reader = _Reader(root, found, MAX_ENTRIES if max_entries is None else max_entries,
                     MAX_BYTES if max_bytes is None else max_bytes, skipped)
    for item in scope(root, touches):
        reader.visit(item)
        if found.problem in ("entries", "bytes"):
            break
    return found


def look_at_settings(root: Path, touches: Sequence[str]) -> Look:
    """The agent settings files now, less whatever the card's Touches already cover."""
    found = look(root, WATCHED, MAX_ENTRIES, WATCHED_MAX_BYTES, WATCHED_SKIPPED)
    listed = scope(root, touches)
    found.entries = {path: value for path, value in found.entries.items() if not under(path, listed)}
    return found


def _status(root: Path) -> List[str]:
    """Every path git lists as changed or untracked, from the top of the repository."""
    out = gitops.run(root, *GIT_STATUS)
    return [entry[3:] for entry in out.split("\0") if len(entry) > 3]


def look_through_git(root: Path, touches: Sequence[str]) -> Look:
    """The files git lists as changed that the card's Touches do not cover, each with what it holds now.

    These are the person's own uncommitted changes when a task begins. Nothing outside the project is
    opened, and nothing is opened through a link: such a path is only noted as listed.
    """
    found = Look()
    top = gitops.toplevel(root)
    if top is None:
        return found  # no git here: nothing is looked at
    found.git = True
    try:
        names = _status(root)
    except gitops.NotText:
        found.stop("git-text")
        return found
    except GitError:
        found.stop("git-error")
        return found
    if len(names) > MAX_STATUS:
        found.stop("git-entries")
        return found
    try:
        inside = os.path.relpath(str(root.resolve()), str(top.resolve())).replace(os.sep, "/")
    except (OSError, ValueError):
        inside = "."
    prefix = "" if inside == "." else inside + "/"
    listed = scope(root, touches)
    reader = _Reader(root, found, MAX_STATUS, MAX_BYTES, ())
    for name in sorted(set(names)):
        name = name[:-1] if name.endswith("/") else name
        beyond = prefix.startswith("../") or not name.startswith(prefix)
        rel = name if beyond else name[len(prefix):]
        if not beyond and (under(rel, listed) or under(rel, (WORKFILES,))):
            continue
        if any(part in SKIPPED for part in rel.split("/")):
            continue  # what running a project's tests writes is no look's business, here as under Touches
        key = rel
        if beyond or not name_is_safe(rel) or reader.is_private(rel):
            key = UNNAMED + digest(name.encode("utf-8", "surrogateescape"))
        found.entries[key] = LISTED if beyond else _held(reader, rel)
    return found


def _held(reader: _Reader, rel: str) -> str:
    """What a path git listed holds now, without opening anything outside the project or through a link."""
    path = reader.root / rel
    try:
        if project.symlink_on_path(reader.root, path) is not None:
            return LISTED
        path.resolve().relative_to(reader.root.resolve())
        mode = os.lstat(str(path)).st_mode
    except ValueError:
        return LISTED
    except OSError:
        return ABSENT
    if not stat.S_ISREG(mode):
        return OTHER
    if reader.bytes_left <= 0:
        return UNREAD  # past the cap, a file is only noted, so a further edit to it is not seen
    value = reader.file(str(path))
    return UNREAD if value is None else value  # reaching the cap here stops the hashing, not the look


def differing(before: Dict[str, str], now: Dict[str, str]) -> List[str]:
    """The paths that are in one look and not the other, or hold something else."""
    return sorted(path for path in set(before) | set(now) if before.get(path) != now.get(path))


def differing_outside(before: Dict[str, str], now: Dict[str, str]) -> List[str]:
    """What differs between two looks through git.

    A file hashed in one look and past the byte cap in the other is not counted: where the cap falls moves
    when another file grows, and that file is the change.
    """
    def same(was: Optional[str], is_now: Optional[str]) -> bool:
        if was == is_now:
            return True
        pair = {was, is_now}
        return UNREAD in pair and any(value is not None and value.startswith("sha256:") for value in pair)

    return sorted(path for path in set(before) | set(now) if not same(before.get(path), now.get(path)))


def changed(before: Dict[str, str], now: Dict[str, str]) -> List[dict]:
    """What differs between two looks at the same Touches: each path, what happened to it, and both hashes."""
    found = []
    for path in differing(before, now):
        was, is_now = before.get(path), now.get(path)
        kind = "added" if was is None else "removed" if is_now is None else "changed"
        found.append({"path": path, "kind": kind, "before": was, "after": is_now})
    return found


def before_record(task: str, step: int, files: Look, settings: Look, outside: Look) -> dict:
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "files": files.as_record(),
            "watched": settings.as_record(), "outside": dict(outside.as_record(), git=outside.git)}


def change_record(task: str, step: int, before_step: int, now: Dict[str, str], found: List[dict]) -> dict:
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "before_step": before_step,
            "tree_sha256": tree_sha256(now), "changed": found}


def outside_record(task: str, step: int, paths: Sequence[str]) -> dict:
    """The files a build changed that its card does not list. A name that may not be written is only counted."""
    named = sorted({path for path in paths if not path.startswith(UNNAMED)})
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "paths": named,
            "unnamed": len({path for path in paths if path.startswith(UNNAMED)})}


def unrecorded_record(task: str, step: int, looks: Sequence[Look]) -> Optional[dict]:
    """The names that could not be written to a record, so the person can find them; None when there are none.

    `dumps` escapes every character outside printing ASCII, so nothing hidden survives into the file. A name
    holding the project's or the home folder's path is only counted.
    """
    names = sorted({name for found in looks for name in found.unrecorded})
    private = sum(found.private for found in looks)
    if not names and not private:
        return None
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "names": names, "private": private}


def loads(data: bytes) -> Optional[dict]:
    """A record `mw` wrote, read back; None when it is not one."""
    try:
        record = json.loads(data.decode("ascii"))
    except (ValueError, UnicodeError):
        return None
    return record if isinstance(record, dict) else None


def read(root: Path, path: Path) -> Tuple[Optional[bytes], Optional[str]]:
    """A record's bytes, or why they were not read (`project.Unreadable`'s reason)."""
    try:
        return project.read_bounded(root, path, MAX_RECORD), None
    except project.Unreadable as exc:
        return None, exc.reason
