"""Project layout, configuration, and scaffolding."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import stat
from typing import Iterable, List, Optional

from . import GuardError, gitops

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"
FORMATS = Path(__file__).resolve().parents[2] / "formats"  # shipped with the plugin; never looked up in a project
MAX_READ = 256 * 1024


class Unreadable(Exception):
    """A file `read_bounded` will not read. `reason`: missing, link, not-regular, too-large or not-utf8."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def symlink_on_path(root: Path, path: Path) -> Optional[Path]:
    """The first part of `path`, from the project root down, that is a symbolic link (dangling or not)."""
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            return current
    return None


def refuse_symlinks(root: Path, paths: Iterable[Path]) -> None:
    """Refuse a path that is, or lies under, a symbolic link: finishing stays inside the project."""
    for path in paths:
        link = symlink_on_path(root, path)
        if link is not None:
            raise GuardError("%s is a symbolic link: finishing reads and writes only real files and folders; "
                             "replace it with a real file or folder, then ask to finish again"
                             % link.relative_to(root))


def read_bounded(root: Path, path: Path, limit: int = MAX_READ) -> bytes:
    """The bytes of a real, regular, UTF-8 file inside the project, of at most `limit` bytes (MAX_READ, unless
    the file is a record `mw` wrote itself, which may be larger).

    Nothing is read through a link, a file that is not a regular file is never opened, and no more than
    `limit` + 1 bytes are ever read. The link check and the read are separate steps, not one.
    """
    try:
        if symlink_on_path(root, path) is not None:
            raise Unreadable("link")
        path.resolve().relative_to(root.resolve())
    except ValueError:
        raise Unreadable("link")  # leads outside the project
    try:
        info = os.lstat(str(path))
    except OSError:
        raise Unreadable("missing")
    if not stat.S_ISREG(info.st_mode):
        raise Unreadable("not-regular")
    if info.st_size > limit:
        raise Unreadable("too-large")
    try:
        with open(str(path), "rb") as f:
            data = f.read(limit + 1)
    except OSError:
        raise Unreadable("missing")
    if len(data) > limit:
        raise Unreadable("too-large")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable("not-utf8")
    return data


class Unwritable(Exception):
    """A file or folder a write helper did not write, make or replace. `reason`: link, not-regular, not-folder,
    exists or failed. `path` is the file, or the part of its path that is in the way."""

    def __init__(self, reason: str, path: Path):
        super().__init__(reason)
        self.reason, self.path = reason, path


def _no_link(root: Path, path: Path) -> None:
    """Refuse a link anywhere on `path` from the project root down, and a path that leads outside the project."""
    link = symlink_on_path(root, path)
    if link is not None:
        raise Unwritable("link", link)
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        raise Unwritable("link", path)  # leads outside the project


def write_own(root: Path, path: Path, data: bytes) -> None:
    """Write a file that only `mw` writes, inside the project: whole, or not at all.

    Nothing is written through a link, and nothing that is not a regular file is replaced. The bytes go to
    a new file beside the target, which then takes its place in one step, so no reader sees half a file.
    """
    _no_link(root, path)
    if os.path.lexists(str(path)) and not stat.S_ISREG(os.lstat(str(path)).st_mode):
        raise Unwritable("not-regular", path)
    beside = path.with_name(".%s.%d.tmp" % (path.name, os.getpid()))
    try:
        os.makedirs(str(path.parent), exist_ok=True)
        handle = os.open(str(beside), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)  # never an existing file or link
        try:
            with os.fdopen(handle, "wb") as f:
                f.write(data)
            os.replace(str(beside), str(path))
        except BaseException:
            os.unlink(str(beside))  # only the file made just above
            raise
    except OSError:
        raise Unwritable("failed", path)


def create_own(root: Path, path: Path, data: bytes) -> None:
    """Make a new file that only `mw` writes, inside the project. Anything already there is never replaced.

    No link may be on the path, and the target is opened for exclusive creation, so neither an existing file
    nor a link nor a FIFO at the target is opened: each is `Unwritable("exists")`. Its folder must exist.
    """
    _no_link(root, path)
    try:
        handle = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        raise Unwritable("exists", path)
    except OSError:
        raise Unwritable("failed", path)
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(data)
    except BaseException:
        try:
            os.unlink(str(path))  # only the file made just above
        except OSError:
            pass
        raise Unwritable("failed", path)


def make_own_dir(root: Path, path: Path) -> List[Path]:
    """Make a folder inside the project, and each missing folder above it. Returns the folders it made.

    No link may be on the path. Each part is looked at without following a link before it is made and again
    after, and must then be a real folder.
    """
    _no_link(root, path)
    made, current = [], root
    for part in path.relative_to(root).parts:
        current = current / part
        try:
            info = os.lstat(str(current))
        except FileNotFoundError:
            try:
                os.mkdir(str(current))
                made.append(current)
            except FileExistsError:
                pass  # made meanwhile: looked at below like any other
            except OSError:
                raise Unwritable("failed", current)
            try:
                info = os.lstat(str(current))
            except OSError:
                raise Unwritable("failed", current)
        except OSError:
            raise Unwritable("failed", current)
        if stat.S_ISLNK(info.st_mode):
            raise Unwritable("link", current)
        if not stat.S_ISDIR(info.st_mode):
            raise Unwritable("not-folder", current)
    return made


def remove_own(root: Path, path: Path) -> bool:
    """Remove a regular file inside the project, only when no link is on its path. Whether it was removed.

    Never raises: a file that is not there, is not a regular file or sits behind a link is left as it is.
    """
    try:
        _no_link(root, path)
        if not stat.S_ISREG(os.lstat(str(path)).st_mode):
            return False
        os.unlink(str(path))
    except (Unwritable, OSError):
        return False
    return True


LOCAL_LINK = (".masterwork is a symbolic link: Masterwork keeps its working files in a real folder at the top of "
              "the project. Replace the link with a real folder, then %s")


def refuse_unwritable(root: Path, exc: Unwritable, again: Optional[str] = None,
                      undone: Optional[str] = None) -> GuardError:
    """The one refusal for each reason a write helper gave. It names the part in the way by its path relative to
    the project (a link itself, never where it points), and the command to run again: `again`, when the caller
    knows it, or the same command. `undone` says what did not happen, when the caller can say it."""
    shown = exc.path.relative_to(root).as_posix()
    tail = "run %s again" % again if again else "run the same command again"
    if exc.reason == "link" and exc.path == paths(root).local:
        return GuardError(LOCAL_LINK % tail + ".")
    if exc.reason == "link":
        return GuardError("%s is a symbolic link, or sits under one. Masterwork writes only real files inside the "
                          "project. Replace it with a real file or folder, then %s." % (shown, tail))
    if exc.reason == "not-regular":
        return GuardError("%s is not a regular file. Replace it with a text file, then %s." % (shown, tail))
    if exc.reason == "not-folder":
        return GuardError("%s is not a folder. Replace it with a folder, then %s." % (shown, tail))
    if exc.reason == "exists":
        return GuardError("%s already exists, so it was not replaced. Move it aside, then %s." % (shown, tail))
    said = ", so %s" % undone if undone else ""
    return GuardError("mw could not write %s%s. Check that the folder can be written to, then %s."
                      % (shown, said, tail))


@dataclass
class Paths:
    root: Path
    mw: Path
    config: Path
    canon: Path
    index: Path
    decisions: Path
    packages: Path
    current: Path
    local: Path
    archive: Path
    briefs: Path


def paths(root: Path) -> Paths:
    mw = root / "masterwork"
    canon = mw / "canon"
    local = root / ".masterwork"
    return Paths(
        root=root, mw=mw, config=mw / "config.yaml", canon=canon,
        index=canon / "index.md", decisions=canon / "decisions",
        packages=local / "packages", current=local / "current", local=local,
        archive=local / "archive", briefs=local / "briefs",
    )


def ensure_local(root: Path) -> Path:
    """Make the workfile folder, which ignores itself. A .gitignore already there, or a link there, is never
    changed. A `.masterwork` that is a link is refused for every command."""
    local = paths(root).local
    ignore = local / ".gitignore"
    try:
        make_own_dir(root, local)
        if not os.path.lexists(str(ignore)):
            create_own(root, ignore, b"*\n")
    except Unwritable as exc:
        if exc.reason != "exists" or exc.path != ignore:  # made meanwhile: left alone, as one already there
            raise refuse_unwritable(root, exc)
    return local


def _holds_a_project(folder: Path) -> bool:
    p = paths(folder)
    if p.config.is_file():
        return True
    # ~/.masterwork is Masterwork's per-user folder, so it does not make the home folder a project.
    return p.local.is_dir() and folder.resolve() != Path.home().resolve()


def find_root(start: Path) -> Path:
    """The top of the project holding `start`.

    The git top level inside a repository; otherwise the nearest folder holding .masterwork/ or
    masterwork/config.yaml; otherwise `start` itself.
    """
    top = gitops.toplevel(start)
    if top is not None:
        return top
    start = Path(os.path.abspath(str(start)))
    return next((folder for folder in (start, *start.parents) if _holds_a_project(folder)), start)


def is_initialized(root: Path) -> bool:
    return paths(root).config.is_file()


def index_or_template(root: Path) -> Path:
    """The project's documents index if it has one, else the plugin's template."""
    index = paths(root).index
    return index if index.is_file() else TEMPLATES / "canon" / "index.md"


def scaffold(root: Path) -> Paths:
    """Write the project layout into the working tree: what a project's first finish needs.

    An index that already exists is kept as it is.
    """
    p = paths(root)
    if p.config.exists():
        raise GuardError("masterwork is already set up here: %s exists" % p.config.relative_to(root))
    p.decisions.mkdir(parents=True, exist_ok=True)
    p.config.write_text((TEMPLATES / "config.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    if not p.index.exists():
        p.index.write_text((TEMPLATES / "canon" / "index.md").read_text(encoding="utf-8"), encoding="utf-8")
    return p
