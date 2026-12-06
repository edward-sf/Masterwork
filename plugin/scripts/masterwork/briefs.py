"""Feature briefs (the idea backlog) and exploration records.

In 0.1 briefs are local workfiles under .masterwork/briefs/; nothing here commits.
"""
from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from . import GuardError, frontmatter, project

STATUSES = ("proposed", "taken", "declined")
TEMPLATE = project.TEMPLATES / "brief.md"
_BRIEF_FILE = re.compile(r"^(B-\d{4})-.*\.md$")
_WRITTEN_NAME = re.compile(r"B-\d{4}-[a-z0-9-]+\.md")  # the form `mw` names a brief's file


@dataclass
class Brief:
    id: str
    title: str
    status: str
    package: Optional[str]
    reason: Optional[str]
    path: Path


def _dir(root: Path) -> Path:
    return project.paths(root).briefs


def _kebab(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _label(path: Path) -> str:
    """How an error names a brief's file: by its name only when it is in the form `mw` writes, else by its id."""
    if _WRITTEN_NAME.fullmatch(path.name):
        return "briefs/%s" % path.name
    return "the brief %s in .masterwork/briefs" % path.name[:len("B-0000")]


def _read(path: Path) -> Brief:
    meta, _ = frontmatter.split(path.read_text(encoding="utf-8"), _label(path))
    return Brief(id=str(meta.get("id")), title=str(meta.get("title")), status=str(meta.get("status")),
                 package=meta.get("package"), reason=meta.get("reason"), path=path)


def list_all(root: Path) -> List[Brief]:
    d = _dir(root)
    if not d.is_dir():
        return []
    found = [_read(f) for f in d.iterdir() if f.is_file() and _BRIEF_FILE.match(f.name)]
    return sorted(found, key=lambda b: b.id)


def get(root: Path, brief_id: str) -> Brief:
    for b in list_all(root):
        if b.id == brief_id:
            return b
    raise GuardError("no feature brief named %r. mw brief list lists them." % brief_id)


def _make(root: Path, folder: Path) -> None:
    try:
        project.make_own_dir(root, folder)
    except project.Unwritable as exc:
        raise project.refuse_unwritable(root, exc)


def create(root: Path, title: str) -> Brief:
    title = " ".join(title.split())
    kebab = _kebab(title)
    if not kebab:
        raise GuardError("the brief title needs letters or digits. Give one with --title '<title>'.")
    d = _dir(root)
    project.ensure_local(root)
    _make(root, d)
    numbers = [int(_BRIEF_FILE.match(f.name).group(1)[2:]) for f in d.iterdir() if _BRIEF_FILE.match(f.name)]
    brief_id = "B-%04d" % (max(numbers, default=0) + 1)
    path = d / ("%s-%s.md" % (brief_id, kebab))
    _, body = frontmatter.split(TEMPLATE.read_text(encoding="utf-8"), "templates/brief.md")
    meta = {"id": brief_id, "title": title, "status": "proposed", "package": None, "reason": None}
    text = frontmatter.join(meta, body.replace("{{id}}", brief_id).replace("{{title}}", title))
    try:
        project.create_own(root, path, text.encode("utf-8"))
    except project.Unwritable as exc:
        raise project.refuse_unwritable(root, exc)
    return _read(path)


def set_status(root: Path, brief_id: str, status: str, package: Optional[str] = None,
               reason: Optional[str] = None) -> Brief:
    if status not in STATUSES:
        raise GuardError("unknown brief status %r: choose one of %s" % (status, ", ".join(STATUSES)))
    b = get(root, brief_id)
    if status == "taken" and not package:
        raise GuardError("a taken brief needs the package it was taken into. Add --package <name>.")
    if status == "declined" and not (reason or "").strip():
        raise GuardError("a declined brief needs a reason. Add --reason '<why>'.")
    meta, body = frontmatter.split(b.path.read_text(encoding="utf-8"), _label(b.path))
    meta["status"] = status
    meta["package"] = package if status == "taken" else None
    meta["reason"] = reason.strip() if status == "declined" else None
    try:
        project.write_own(root, b.path, frontmatter.join(meta, body).encode("utf-8"))
    except project.Unwritable as exc:
        raise project.refuse_unwritable(root, exc)
    return _read(b.path)


def record_exploration(root: Path, ideas: List[Tuple[str, str]]) -> Path:
    if not ideas:
        raise GuardError("an exploration record needs at least one idea. Add --idea 'title::verdict'.")
    for title, verdict in ideas:
        if not title.strip() or not verdict.strip():
            raise GuardError("each idea needs a title and a verdict. Give each as --idea 'title::verdict'.")
    d = _dir(root) / "explorations"
    project.ensure_local(root)
    _make(root, d)
    today = datetime.date.today().isoformat()
    lines = ["# Exploration %s" % today, ""]
    lines.extend("- **%s**: %s" % (t.strip(), v.strip()) for t, v in ideas)
    text = "\n".join(lines) + "\n"
    n = 1
    while True:
        path = d / ("%s-%d.md" % (today, n))
        try:
            project.create_own(root, path, text.encode("utf-8"))  # exclusive create: never overwrite
            return path
        except project.Unwritable as exc:
            if exc.reason != "exists":
                raise project.refuse_unwritable(root, exc)
            n += 1
