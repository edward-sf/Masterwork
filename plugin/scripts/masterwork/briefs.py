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


def _read(path: Path) -> Brief:
    meta, _ = frontmatter.split(path.read_text(encoding="utf-8"), "briefs/%s" % path.name)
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
    raise GuardError("no feature brief named %s" % brief_id)


def create(root: Path, title: str) -> Brief:
    title = " ".join(title.split())
    kebab = _kebab(title)
    if not kebab:
        raise GuardError("the brief title needs letters or digits")
    d = _dir(root)
    project.ensure_local(root)
    d.mkdir(parents=True, exist_ok=True)
    numbers = [int(_BRIEF_FILE.match(f.name).group(1)[2:]) for f in d.iterdir() if _BRIEF_FILE.match(f.name)]
    brief_id = "B-%04d" % (max(numbers, default=0) + 1)
    path = d / ("%s-%s.md" % (brief_id, kebab))
    _, body = frontmatter.split(TEMPLATE.read_text(encoding="utf-8"), "templates/brief.md")
    meta = {"id": brief_id, "title": title, "status": "proposed", "package": None, "reason": None}
    path.write_text(frontmatter.join(meta, body.replace("{{id}}", brief_id).replace("{{title}}", title)),
                    encoding="utf-8")
    return _read(path)


def set_status(root: Path, brief_id: str, status: str, package: Optional[str] = None,
               reason: Optional[str] = None) -> Brief:
    if status not in STATUSES:
        raise GuardError("unknown brief status %r: choose one of %s" % (status, ", ".join(STATUSES)))
    b = get(root, brief_id)
    if status == "taken" and not package:
        raise GuardError("a taken brief needs the package it was taken into")
    if status == "declined" and not (reason or "").strip():
        raise GuardError("a declined brief needs a reason")
    meta, body = frontmatter.split(b.path.read_text(encoding="utf-8"), "briefs/%s" % b.path.name)
    meta["status"] = status
    meta["package"] = package if status == "taken" else None
    meta["reason"] = reason.strip() if status == "declined" else None
    b.path.write_text(frontmatter.join(meta, body), encoding="utf-8")
    return _read(b.path)


def record_exploration(root: Path, ideas: List[Tuple[str, str]]) -> Path:
    if not ideas:
        raise GuardError("an exploration record needs at least one idea")
    for title, verdict in ideas:
        if not title.strip() or not verdict.strip():
            raise GuardError("each idea needs a title and a verdict")
    d = _dir(root) / "explorations"
    project.ensure_local(root)
    d.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    lines = ["# Exploration %s" % today, ""]
    lines.extend("- **%s**: %s" % (t.strip(), v.strip()) for t, v in ideas)
    text = "\n".join(lines) + "\n"
    n = 1
    while True:
        path = d / ("%s-%d.md" % (today, n))
        try:
            with path.open("x", encoding="utf-8") as f:  # exclusive create: never overwrite
                f.write(text)
            return path
        except FileExistsError:
            n += 1
