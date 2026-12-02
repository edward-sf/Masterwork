"""The canonical-artifact index: masterwork/canon/index.md."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from . import MasterworkError, frontmatter

STATES = ("present", "not-applicable", "undecided")
KEYS = ("file", "owner", "state", "reason", "user_facing", "dangerous")


@dataclass
class CanonEntry:
    file: str
    owner: str
    state: str
    reason: Optional[str]
    user_facing: bool
    dangerous: bool


def _source(path: Path) -> str:
    return "masterwork/canon/%s" % path.name


def load_index(path: Path) -> List[CanonEntry]:
    meta, _ = frontmatter.split(path.read_text(encoding="utf-8"), _source(path))
    items = meta.get("artifacts")
    if not isinstance(items, list):
        raise MasterworkError("%s: 'artifacts' must be a list" % _source(path))
    entries = []
    for item in items:
        if not isinstance(item, dict) or any(k not in item for k in KEYS):
            raise MasterworkError("%s: each artifact needs %s" % (_source(path), ", ".join(KEYS)))
        if item["state"] not in STATES:
            raise MasterworkError("%s: %s has unknown state %r" % (_source(path), item["file"], item["state"]))
        entries.append(CanonEntry(**{k: item[k] for k in KEYS}))
    return entries


def save_index(path: Path, entries: List[CanonEntry]) -> None:
    meta, body = frontmatter.split(path.read_text(encoding="utf-8"), _source(path))
    meta["artifacts"] = [{k: getattr(e, k) for k in KEYS} for e in entries]
    path.write_text(frontmatter.join(meta, body), encoding="utf-8")


def entry(entries: List[CanonEntry], file: str) -> CanonEntry:
    for e in entries:
        if e.file == file:
            return e
    raise MasterworkError("no canonical artifact named %s" % file)
