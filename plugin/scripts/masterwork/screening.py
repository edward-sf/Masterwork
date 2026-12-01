"""Screening: dangerous-class Roles look at every package, whatever sections it touches."""
from __future__ import annotations

from pathlib import Path
from typing import List

from . import GuardError, package

OUTCOMES = ("clear", "flagged")
DONE = ("clear", "reviewed", "n/a")


def outstanding(m: package.Manifest) -> List[str]:
    return sorted(r for r, v in m.screening.items() if v not in DONE)


def append_log(root: Path, slug: str, text: str) -> Path:
    f = package.dir_for(root, slug) / "decision-log.md"
    old = f.read_text(encoding="utf-8") if f.is_file() else ""
    if old and not old.endswith("\n"):
        old += "\n"
    f.write_text(old + "\n" + text.rstrip("\n") + "\n", encoding="utf-8")
    return f


def _role(m: package.Manifest, role: str) -> None:
    if role not in m.screening:
        raise GuardError("%s does not screen package %s: choose one of %s"
                         % (role, m.slug, ", ".join(sorted(m.screening)) or "none"))
    if m.screening[role] == "n/a":
        raise GuardError("%s screening is not applicable to package %s" % (role, m.slug))


def _note(note: str) -> str:
    note = " ".join((note or "").split())
    if not note:
        raise GuardError("a note is required")
    return note


def record(root: Path, slug: str, role: str, outcome: str, note: str) -> None:
    if outcome not in OUTCOMES:
        raise GuardError("screening outcome must be one of: %s" % ", ".join(OUTCOMES))
    m = package.load(root, slug)
    package.require_shaping(m)
    _role(m, role)
    if m.screening[role] != "pending":
        raise GuardError("%s has already screened package %s (%s): a flagged screen is cleared only by "
                         "a full review" % (role, slug, m.screening[role]))
    note = _note(note)
    m.screening[role] = outcome
    append_log(root, slug, "Screening — %s: %s — %s" % (role, outcome, note))
    package.save(root, m)


def reviewed(root: Path, slug: str, role: str, note: str) -> None:
    m = package.load(root, slug)
    package.require_shaping(m)
    _role(m, role)
    if m.screening[role] != "flagged":
        raise GuardError("%s has not flagged package %s: only a flagged screen needs a full review"
                         % (role, slug))
    note = _note(note)
    m.screening[role] = "reviewed"
    append_log(root, slug, "Screening — %s: reviewed — %s" % (role, note))
    package.save(root, m)
