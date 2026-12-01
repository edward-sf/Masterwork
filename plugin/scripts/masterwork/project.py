"""Project layout, configuration, and scaffolding."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import stat
from typing import Iterable, Optional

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
    """A file `write_own` did not write. `reason`: link, not-regular or failed. `path` is the file, or the
    part of its path that is in the way."""

    def __init__(self, reason: str, path: Path):
        super().__init__(reason)
        self.reason, self.path = reason, path


def write_own(root: Path, path: Path, data: bytes) -> None:
    """Write a file that only `mw` writes, inside the project: whole, or not at all.

    Nothing is written through a link, and nothing that is not a regular file is replaced. The bytes go to
    a new file beside the target, which then takes its place in one step, so no reader sees half a file.
    """
    link = symlink_on_path(root, path)
    if link is not None:
        raise Unwritable("link", link)
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        raise Unwritable("link", path)  # leads outside the project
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
    """Make the workfile folder, which ignores itself. A .gitignore already there is never changed."""
    local = paths(root).local
    local.mkdir(parents=True, exist_ok=True)
    try:
        with (local / ".gitignore").open("x", encoding="utf-8") as f:  # exclusive: nor written through a link
            f.write("*\n")
    except FileExistsError:
        pass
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
