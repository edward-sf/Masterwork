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
    return parse_index(path.read_text(encoding="utf-8"), _source(path))


def parse_index(text: str, source: str) -> List[CanonEntry]:
    """The entries of an index's text. `source` names the index in an error, which quotes nothing from it."""
    meta, _ = frontmatter.split(text, source)
    items = meta.get("artifacts")
    if not isinstance(items, list):
        raise MasterworkError("%s: 'artifacts' must be a list" % source)
    entries = []
    for item in items:
        if not isinstance(item, dict) or any(k not in item for k in KEYS):
            raise MasterworkError("%s: each artifact needs %s" % (source, ", ".join(KEYS)))
        if item["state"] not in STATES:  # nothing from the index is repeated: the entry is named by its place
            raise MasterworkError("%s: entry %d has a state that is not one of %s or %s. Fix that entry, then run "
                                  "the command again." % (source, len(entries) + 1, ", ".join(STATES[:-1]),
                                                          STATES[-1]))
        entries.append(CanonEntry(**{k: item[k] for k in KEYS}))
    return entries


def render_index(text: str, entries: List[CanonEntry], source: str = "masterwork/canon/index.md") -> str:
    """An index's text with its entries replaced by `entries`, and the rest kept. Nothing is read or written."""
    meta, body = frontmatter.split(text, source)
    meta["artifacts"] = [{k: getattr(e, k) for k in KEYS} for e in entries]
    return frontmatter.join(meta, body)


def entry(entries: List[CanonEntry], file: str) -> CanonEntry:
    for e in entries:
        if e.file == file:
            return e
    raise MasterworkError("masterwork/canon/index.md has no entry for %r. Name one of the seven project documents "
                          "exactly, such as PRODUCT.md." % file)
