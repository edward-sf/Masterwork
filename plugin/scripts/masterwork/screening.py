"""Screening: dangerous-class Roles look at every package, whatever sections it touches."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from . import GuardError, MasterworkError, package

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


# --- the security read of a production plan ---

READER = "security-engineer"  # the one Role that reads a plan before the person is asked


def plan_read(root: Path, slug: str, outcome: str, note: str) -> None:
    """Record the outcome of the Security Engineer's read of the plan, against the plan's hash as it is now.

    `mw` works the hash out itself; it is never taken from the caller. What this proves is that an outcome was
    recorded while the plan was exactly this one. Not that the plan was read, or read with care.
    """
    from . import escalation, plan  # both import this package's modules; neither is needed to load this one

    if outcome not in package.PLAN_READ_OUTCOMES:
        raise GuardError("a plan read outcome must be one of: clear, flagged or reviewed")
    m = package.load(root, slug)
    package.require_shaping(m)
    escalation.require_no_dangerous(root, slug)
    digest = plan.sha256(root, slug)
    if digest is None:
        raise GuardError("package %s has no production plan, so there is nothing to read. A plan would be at %s."
                         % (slug, plan.rel(root, plan.path(root, slug))))
    if outcome == "reviewed" and m.plan_read != {"outcome": "flagged", "sha256": digest}:
        raise GuardError("the plan has not been flagged as it is now, so there is nothing to review. Only a flagged "
                         "read needs a full review. Record clear or flagged instead.")
    note = _note(note)
    m.plan_read = {"outcome": outcome, "sha256": digest}
    append_log(root, slug, "Screening \u2014 %s: plan read %s \u2014 plan sha256 %s \u2014 %s"
               % (READER, outcome, digest, note))  # the only place the note is written
    package.save(root, m)


def plan_read_problem(root: Path, m: package.Manifest) -> Optional[str]:
    """Why a package's plan cannot be agreed yet, as far as its security read goes; None when it can."""
    from . import plan

    digest = plan.sha256(root, m.slug)
    if digest is None:  # no plan, so there is nothing to read
        return None
    again = "mw screening plan-read %s <clear|flagged> '<note>'" % m.slug
    if m.plan_read is None:
        return "the production plan has not had its security read. After the Security Engineer reads it, run " + again
    if m.plan_read["sha256"] != digest:
        return ("the production plan changed after its security read, so the read no longer covers it. Have the "
                "Security Engineer read the plan again, then run " + again)
    if m.plan_read["outcome"] == "flagged":
        return ("the Security Engineer flagged the production plan. After a full review, run mw screening plan-read "
                "%s reviewed '<note>'" % m.slug)
    return None


def plan_read_line(root: Path, m: package.Manifest) -> Optional[str]:
    """The line `mw package status` adds for a package that has a plan; None for one that has none."""
    from . import plan

    try:
        digest = plan.sha256(root, m.slug)
    except MasterworkError:
        return None  # a plan that cannot be read is reported by mw production status
    if digest is None:
        return None
    if m.plan_read is None:
        stands = "not recorded"
    elif m.plan_read["sha256"] != digest:
        stands = "out of date (the plan changed after it was read)"
    else:
        stands = m.plan_read["outcome"]
    return "security read of the plan: %s" % stands
