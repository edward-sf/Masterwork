"""What a build changed, worked out by `mw` itself, with or without git.

`mw` records the files a task's card lists (its Touches) when the task begins and again when its build is
passed, and what differs between the two is the change. A record holds paths, kinds and hashes, never a
file's contents, and never a copy of any file.

Two more looks are taken at the same two moments, so that a build which changed something its card does
not list can be stopped: a fixed list of agent settings files, with or without git; and, where the project
uses git, the files git lists as changed. The look through git is a check on changes nobody hid, not a
barrier: it relies on what git reports.

Given a key, a look also keeps a short keyed hash of each line of each file it hashes, from the same bytes, so
a change record can say which lines are new or changed (`_compare`). A line's text is never kept. Data, log,
secret and key files, by a fixed list of names, get no line hashes, and neither does a file past a limit.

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
# Line hashes: a file has them only below these limits, and a record holds at most RECORD_MAX_LINES of them.
LINE_MAX_BYTES = CHUNK         # the file fits in the first piece read
LINE_MAX_LINES = 5000
RECORD_MAX_LINES = 200000
LINE_HEX = 16                  # 64 bits of SHA-256 over the key and the line
# Files that get no line hashes, matched without regard to case: data, log, secret and key files. A fixed list,
# and it can miss a file. The secret names are the ones a path the person's words name is refused for (`is_secret`),
# the one list for both.
DATA_ENDINGS = (".csv", ".tsv", ".jsonl", ".ndjson", ".sql", ".dump", ".log", ".ldif", ".vcf", ".ics", ".eml",
                ".mbox")
SECRET_ENDINGS = (".pem", ".key", ".p12", ".pfx")
SECRET_PREFIXES = (".env", "id_rsa", "id_ed25519", "credentials")  # `.env`, `.env.local`, `.envrc` and the like
SECRET_NAMES = (".npmrc", ".netrc", ".pypirc")
SECRET_INSIDE = ("token",)     # anywhere in the name
SECRET_FOLDERS = (".ssh", ".aws", ".gnupg")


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
    lines: Dict[str, str] = field(default_factory=dict)    # given a key: each file's line hashes, joined; never kept
                                                           # in `as_record`, so only the caller decides where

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


def is_secret(rel: str) -> bool:
    """Whether a path is an environment, key or credential file by its name, or inside such a folder."""
    parts = rel.casefold().split("/")
    name = parts[-1]
    return (name.endswith(SECRET_ENDINGS) or name.startswith(SECRET_PREFIXES) or name in SECRET_NAMES
            or any(word in name for word in SECRET_INSIDE) or any(part in SECRET_FOLDERS for part in parts[:-1]))


def has_no_lines(rel: str) -> bool:
    """Whether a path is a data, log, secret or key file by its name, so it gets no line hashes."""
    return rel.casefold().endswith(DATA_ENDINGS) or is_secret(rel)


def line_hashes(data: bytes, salt: bytes) -> Optional[List[str]]:
    """A keyed hash of each line, a line ending in `\n` or at the end of the file; None past a limit.

    None for a file with a NUL byte, over LINE_MAX_BYTES or LINE_MAX_LINES, or with a carriage return that is
    not part of `\r\n`, where a reader's line numbers could differ from these.
    """
    if len(data) > LINE_MAX_BYTES or b"\0" in data or b"\r" in data.replace(b"\r\n", b""):
        return None
    pieces = data.split(b"\n")
    if not pieces[-1]:
        pieces.pop()  # the file ends with a line ending, or is empty
    if len(pieces) > LINE_MAX_LINES:
        return None
    keyed, found = hashlib.sha256(salt), []
    last = len(pieces) - 1
    for number, piece in enumerate(pieces):
        one = keyed.copy()
        one.update(piece if number == last and not data.endswith(b"\n") else piece + b"\n")
        found.append(one.hexdigest()[:LINE_HEX])
    return found


class _Reader:
    """Hashes files for one look, up to its caps, and given a key the lines of each, up to theirs."""

    def __init__(self, root: Path, look: Look, max_entries: int, max_bytes: int, skipped: Sequence[str],
                 names: Sequence[str] = SKIPPED, salt: Optional[bytes] = None):
        self.root, self.look, self.skipped, self.names = root, look, tuple(skipped), tuple(names)
        self.entries_left, self.bytes_left = max_entries, max_bytes
        self.salt, self.lines_left = salt, RECORD_MAX_LINES
        self.private_roots, self.home = stages.private_paths(root)

    def is_private(self, rel: str) -> bool:
        return any(path in rel for path in self.private_roots) or bool(self.home and self.home in rel)

    def record(self, rel: str, value: Optional[str], lines: Optional[List[str]] = None) -> None:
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
            if lines is not None and len(lines) <= self.lines_left:  # past the record's budget: no lines
                self.lines_left -= len(lines)
                self.look.lines[rel] = "".join(lines)

    def file(self, path: str) -> Optional[str]:
        """The hash of a regular file's contents, read in pieces; None once the byte cap is passed."""
        return self.read(path, None)[0]

    def read(self, path: str, rel: Optional[str]) -> Tuple[Optional[str], Optional[List[str]]]:
        """The file's hash, and given a key and a name not on the list, its line hashes from the same bytes."""
        sha, first, more = hashlib.sha256(), b"", False
        try:
            with open(path, "rb") as f:
                while True:
                    piece = f.read(CHUNK)
                    if not piece:
                        break
                    self.bytes_left -= len(piece)
                    if self.bytes_left < 0:
                        return None, None  # the caller decides what passing the cap means for its look
                    sha.update(piece)
                    if first:
                        more = True
                    else:
                        first = piece
        except OSError:
            return OTHER, None
        lines = None
        if self.salt is not None and rel is not None and not more and not has_no_lines(rel):
            lines = line_hashes(first, self.salt)
        return "sha256:%s" % sha.hexdigest(), lines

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
            self.record(rel, *self.read(str(path), rel))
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
            if entry.name in self.names or child in self.skipped:
                continue
            if entry.is_symlink():
                self.record(child, self.link(entry.path))
            elif entry.is_dir(follow_symlinks=False):
                self.walk(child)
            elif entry.is_file(follow_symlinks=False):
                self.record(child, *self.read(entry.path, child))
            else:
                self.record(child, OTHER)


def look(root: Path, touches: Sequence[str], max_entries: Optional[int] = None, max_bytes: Optional[int] = None,
         skipped: Sequence[str] = (), names: Sequence[str] = SKIPPED, salt: Optional[bytes] = None) -> Look:
    """What is under a card's Touches now, up to the caps (MAX_ENTRIES and MAX_BYTES unless others are given).

    `skipped` are paths left out; `names` are folder and file names left out wherever they are met. Given a
    `salt`, the key, each file's line hashes are in `lines`, where its limits allow.
    """
    found = Look()
    reader = _Reader(root, found, MAX_ENTRIES if max_entries is None else max_entries,
                     MAX_BYTES if max_bytes is None else max_bytes, skipped, names, salt)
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


def _rising(pairs: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """The longest run of pairs, taken in order, whose first numbers rise: a patience pass, with its own search."""
    tails: List[int] = []           # for each length, the pair that ends the best run of it found so far
    back = [-1] * len(pairs)
    for k, (i, _) in enumerate(pairs):
        low, high = 0, len(tails)
        while low < high:
            middle = (low + high) // 2
            if pairs[tails[middle]][0] < i:
                low = middle + 1
            else:
                high = middle
        back[k] = tails[low - 1] if low else -1
        if low == len(tails):
            tails.append(k)
        else:
            tails[low] = k
    run, k = [], tails[-1] if tails else -1
    while k >= 0:
        run.append(pairs[k])
        k = back[k]
    return run[::-1]


def _once(lines: Sequence[str], start: int, end: int) -> Dict[str, int]:
    """Each line that occurs exactly once in lines[start:end], with where it is."""
    where: Dict[str, int] = {}
    seen = set()
    for at in range(start, end):
        line = lines[at]
        if line in seen:
            where.pop(line, None)
        else:
            seen.add(line)
            where[line] = at
    return where


def _compare(old: Sequence[str], new: Sequence[str]) -> List[dict]:
    """Which lines of `new` are new or changed, and where lines of `old` were taken out, as line numbers.

    It trims the equal start and end; anchors on lines that occur once on each side and are equal, keeping the
    longest run of them that rises on both; then extends equal lines into each gap from both ends. What is left
    in a gap is listed. Every line not listed is matched to an equal line of the other side, in order, so it
    can list too much and never too little. Its time is O(n log n), and it imports nothing.
    """
    low, old_end, new_end = 0, len(old), len(new)
    while low < old_end and low < new_end and old[low] == new[low]:
        low += 1
    while old_end > low and new_end > low and old[old_end - 1] == new[new_end - 1]:
        old_end, new_end = old_end - 1, new_end - 1
    in_old, in_new = _once(old, low, old_end), _once(new, low, new_end)
    pairs = [(in_old[line], at) for line, at in sorted(in_new.items(), key=lambda item: item[1]) if line in in_old]
    found: List[dict] = []
    o, n = low, low
    for i, j in _rising(pairs) + [(old_end, new_end)]:
        while o < i and n < j and old[o] == new[n]:
            o, n = o + 1, n + 1
        o_end, n_end = i, j
        while o_end > o and n_end > n and old[o_end - 1] == new[n_end - 1]:
            o_end, n_end = o_end - 1, n_end - 1
        if n_end > n:
            found.append({"from": n + 1, "to": n_end, "removed": o_end - o})
        elif o_end > o:
            found.append({"after": n, "removed": o_end - o})
        o, n = i + 1, j + 1
    return found


def _split(held: object) -> Optional[List[str]]:
    """A file's line hashes as a look or a record holds them, joined; None when they are not in that form."""
    if not isinstance(held, str) or len(held) % LINE_HEX or held.strip("0123456789abcdef"):
        return None
    return [held[at:at + LINE_HEX] for at in range(0, len(held), LINE_HEX)]


def _lines(was: object, is_now: object) -> Optional[List[dict]]:
    """A changed file's `lines`: None when either side has no line hashes, or no line was found changed."""
    old, new = _split(was), _split(is_now)
    if old is None or new is None:
        return None
    return _compare(old, new) or None


def changed(before: Dict[str, str], now: Dict[str, str], before_lines: Optional[Dict[str, str]] = None,
            now_lines: Optional[Dict[str, str]] = None) -> List[dict]:
    """What differs between two looks at the same Touches: each path, what happened to it, both hashes, and
    the line numbers that are new or changed (`lines`), from each side's line hashes where both have them.

    `lines` is None for a file added or removed, and for a changed file where `mw` cannot tell.
    """
    found = []
    for path in differing(before, now):
        was, is_now = before.get(path), now.get(path)
        kind = "added" if was is None else "removed" if is_now is None else "changed"
        lines = _lines((before_lines or {}).get(path), (now_lines or {}).get(path)) if kind == "changed" else None
        found.append({"path": path, "kind": kind, "before": was, "after": is_now, "lines": lines})
    return found


def before_record(task: str, step: int, files: Look, settings: Look, outside: Look, git_state: Look) -> dict:
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "files": files.as_record(),
            "watched": settings.as_record(), "outside": dict(outside.as_record(), git=outside.git),
            "git_state": dict(git_state.as_record(), git=git_state.git)}


def is_watched(path: str) -> bool:
    """Whether a path is one of the agent settings files, or inside one of their folders."""
    return under(path, [item.rstrip("/") for item in WATCHED]) and not under(path, WATCHED_SKIPPED)


def change_record(task: str, step: int, before_step: int, now: Dict[str, str], found: List[dict],
                  counted_from: str = "task") -> dict:
    """`counted_from` says what the record counts from: `task`, when the task began, or `run`, its start."""
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "before_step": before_step,
            "counted_from": counted_from, "tree_sha256": tree_sha256(now), "changed": found}


def outside_record(task: str, step: int, paths: Sequence[str], settings: Optional[Dict[str, str]] = None,
                   git: Optional[Dict[str, str]] = None) -> dict:
    """What a refusal found changed that a card does not list. A name that may not be written is only counted.

    `paths` are files outside the card's Touches that are not agent settings files. `settings` are the agent
    settings files that differ, each with what it holds now. `git` are the labels of git's own state that
    differ, each with its hash now. Paths, labels and hashes only.
    """
    named = sorted({path for path in paths if not path.startswith(UNNAMED)})
    return {"schema_version": SCHEMA_VERSION, "task": task, "step": step, "paths": named,
            "unnamed": len({path for path in paths if path.startswith(UNNAMED)}),
            "settings": dict(settings or {}), "git": dict(git or {})}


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


# --- git's own state ---

NO_GIT = "none"                 # the value of `where` in a project that has no git
GIT_MAX_ENTRIES = 1000          # files in git's hooks folder
GIT_MAX_BYTES = 16 * 1024 * 1024
# Git's own files that change what git reports or what it runs. Fixed names, read only to be hashed.
GIT_FILES = ("config", "config.worktree", "commondir", "info/exclude", "info/attributes", "info/sparse-checkout",
             "info/grafts")
GIT_LABELS = ("where", "settings", "index-flags", "head", "refs", "staging")  # the order they are reported in
GIT_KINDS = {"where": "where git is", "settings": "git's own settings", "index-flags": "git's own settings",
             "head": "commits and branches", "refs": "commits and branches", "staging": "staging"}
GIT_KIND_ORDER = ("where git is", "git's own settings", "commits and branches", "staging")
GIT_ACCEPTABLE = ("head", "refs", "staging")  # what a person may say they changed themselves


class _Incomplete(Exception):
    def __init__(self, problem: str) -> None:
        super().__init__(problem)
        self.problem = problem


def _own_file(folder: str, rel: str, left: List[int]) -> str:
    """What one of git's own files holds, as a hash; `absent` when it is not there. Never through a link."""
    path = os.path.join(folder, *rel.split("/"))
    at = folder
    for part in rel.split("/"):
        at = os.path.join(at, part)
        if os.path.islink(at):
            raise _Incomplete("git-link")
    try:
        mode = os.lstat(path).st_mode
    except OSError:
        return ABSENT
    if not stat.S_ISREG(mode):
        return OTHER
    sha = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while True:
                piece = f.read(CHUNK)
                if not piece:
                    break
                left[0] -= len(piece)
                if left[0] < 0:
                    raise _Incomplete("git-size")
                sha.update(piece)
    except OSError:
        return OTHER
    return sha.hexdigest()


def _own_settings(folders: Sequence[str]) -> str:
    """One hash for git's own files in its folders: the fixed names, and each entry of the hooks folder."""
    left, held = [GIT_MAX_BYTES], []
    for number, folder in enumerate(folders):
        for rel in GIT_FILES:
            held.append([number, rel, _own_file(folder, rel, left)])
        hooks = os.path.join(folder, "hooks")
        if os.path.islink(hooks):
            raise _Incomplete("git-link")
        try:
            names = sorted(os.listdir(hooks))
        except OSError:
            names = []
        if len(names) > GIT_MAX_ENTRIES:
            raise _Incomplete("git-size")
        for name in names:  # a name goes into the hash, never into a record
            held.append([number, "hooks", digest(os.fsencode(name)), _own_file(folder, "hooks/" + name, left)])
    return digest(json.dumps(held, ensure_ascii=True, separators=(",", ":")).encode("ascii"))


def _said(root: Path, *args: str) -> str:
    return digest(gitops.run(root, *args).encode("utf-8", "surrogateescape"))


def look_at_git(root: Path, before: Optional[Dict[str, str]] = None) -> Look:
    """Git's own state now, under fixed labels, each with a hash. No path and no text from git is kept.

    Given the state when a task began, each part is compared as soon as it is known, and the look stops at
    the first part that differs: where git is before any file under it is opened, and git's own files
    before any command that reads the index. So a changed setting is found before git can act on it.
    """
    found = Look()

    def moved(label: str) -> bool:
        return before is not None and before.get(label) != found.entries[label]

    if gitops.toplevel(root) is None:
        found.entries["where"] = NO_GIT
        return found
    found.git = True
    try:
        own = gitops.run(root, "rev-parse", "--absolute-git-dir").strip()
        common = gitops.run(root, "rev-parse", "--git-common-dir").strip()
        common = os.path.normpath(os.path.join(str(root), common))
        found.entries["where"] = digest(json.dumps([own, common]).encode("utf-8", "surrogateescape"))
        if moved("where"):
            return found
        found.entries["settings"] = _own_settings([own] if common == os.path.normpath(own) else [own, common])
        if moved("settings"):
            return found
        try:
            commit = _said(root, "rev-parse", "--verify", "-q", "HEAD")
        except gitops.NotText:
            raise
        except GitError:  # no commit yet: a state, not an error
            commit = "unborn"
        found.entries["head"] = digest(json.dumps([_own_file(own, "HEAD", [GIT_MAX_BYTES]), commit]).encode("ascii"))
        found.entries["refs"] = digest("".join(
            _said(root, "rev-parse", *args) for args in (
                ("--symbolic-full-name", "--branches", "--tags"), ("--branches", "--tags"),
                ("--symbolic-full-name", "--glob=refs/replace/*"), ("--glob=refs/replace/*",))).encode("ascii"))
        found.entries["staging"] = _said(root, "ls-files", "--stage", "-z")
        flagged = sorted(entry for entry in gitops.run(root, "ls-files", "-v", "-z").split("\0")
                         if entry and not entry.startswith(("H ", "M ")))
        found.entries["index-flags"] = digest("\0".join(flagged).encode("utf-8", "surrogateescape"))
    except gitops.NotText:
        found.stop("git-text")
    except GitError:
        found.stop("git-error")
    except _Incomplete as exc:
        found.stop(exc.problem)
    return found


def git_differing(before: Dict[str, str], now: Dict[str, str]) -> List[str]:
    """The labels whose state differs, in one fixed order. A look that stopped early holds only what it reached."""
    return [label for label in GIT_LABELS if label in now and before.get(label) != now[label]]


def git_kinds(labels: Sequence[str]) -> List[str]:
    """The kinds a refusal names for these labels, in one fixed order."""
    named = {GIT_KINDS[label] for label in labels}
    return [kind for kind in GIT_KIND_ORDER if kind in named]


def acceptable(labels: Sequence[str]) -> bool:
    """Whether a person may say they made these changes: never where git is, its settings or its file flags."""
    return bool(labels) and all(label in GIT_ACCEPTABLE for label in labels)


# --- risky kinds of change ---

# A fixed list, and it can miss a file. Each kind: its id, the words for it, and its rules. A rule ending in
# `/` is a folder at the top of the project; `**/name` is a file name anywhere, where `*` stands for any run
# of characters; anything else is one file at the top of the project.
CATEGORIES = (
    ("agent-settings", "agent settings files", WATCHED),
    ("ci", "CI files", (".github/workflows/", ".gitlab-ci.yml", ".circleci/", ".travis.yml", "azure-pipelines.yml",
                        "bitbucket-pipelines.yml", ".buildkite/", "Jenkinsfile")),
    ("hooks", "hook files", (".husky/", ".pre-commit-config.yaml", "lefthook.yml", ".lefthook.yml", ".githooks/")),
    ("git-files", "git setup files", ("**/.gitattributes", "**/.gitignore", "**/.gitmodules")),
    ("manifests", "dependency files", tuple("**/" + name for name in (
        "package.json", "package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml",
        "requirements*.txt", "pyproject.toml", "setup.py", "setup.cfg", "Pipfile", "Pipfile.lock", "poetry.lock",
        "uv.lock", "Gemfile", "Gemfile.lock", "*.gemspec", "go.mod", "go.sum", "Cargo.toml", "Cargo.lock",
        "composer.json", "composer.lock", "pom.xml", "build.gradle", "build.gradle.kts"))),
)


def _fits(name: str, pattern: str) -> bool:
    head, star, tail = pattern.partition("*")
    if not star:
        return name == pattern
    return len(name) >= len(head) + len(tail) and name.startswith(head) and name.endswith(tail)


def _in_category(path: str, rules: Sequence[str]) -> bool:
    path = path.casefold()
    for rule in rules:
        rule = rule.casefold()
        if rule.startswith("**/"):
            if _fits(path.rsplit("/", 1)[-1], rule[3:]):
                return True
        elif rule.endswith("/"):
            if path.startswith(rule) or path == rule[:-1]:
                return True
        elif path == rule:
            return True
    return False


def categorise(paths: Sequence[str]) -> Dict[str, int]:
    """How many of these paths fall in each risky kind. A path counts once, in the first kind it fits."""
    counts: Dict[str, int] = {}
    for path in paths:
        for kind, _, rules in CATEGORIES:
            if _in_category(path, rules):
                counts[kind] = counts.get(kind, 0) + 1
                break
    return counts


def risky_said(counts: Dict[str, int]) -> str:
    """The kinds found, in the list's own order, each with its count, joined so each reads as one item."""
    return "; ".join("%s (%d)" % (label, counts[kind]) for kind, label, _ in CATEGORIES if counts.get(kind))
