"""The package state machine: every transition is checked here, in code."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from . import GuardError, conflicts, escalation, package, screening
from .screening import append_log

STATES = ("draft", "shaping", "approved", "finished", "abandoned")


def _allowed(m: package.Manifest) -> Tuple[str, ...]:
    # finished and abandoned are reached only by mw package finish and abandon, which archive the package
    return {"draft": ("shaping",), "shaping": ("approved",)}.get(m.state, ())


def assert_spec_frozen(root: Path, m: package.Manifest) -> None:
    if m.approved_spec_sha256 is None or m.approved_spec_sha256 != package.spec_sha256(root, m.slug):
        raise GuardError("spec.md changed since approval: amend the package with "
                         "mw package amend %s --reason '<why>'" % m.slug)


def _refuse(problems: List[str]) -> None:
    if problems:
        raise GuardError("; ".join(problems))


def _open_and_screening(m: package.Manifest) -> List[str]:
    problems = ["open escalation %s must be settled" % e.id for e in m.escalations if e.status == "open"]
    problems += ["%s has not screened the package" % r for r in screening.outstanding(m)]
    return problems


def _check_approval(root: Path, m: package.Manifest) -> List[str]:
    problems = _open_and_screening(m)
    if m.kind == "adoption":
        problems += ["artifact %s is undecided: mark it present or not-applicable" % e.file
                     for e in escalation.effective_index(root, m.slug) if e.state == "undecided"]
    problems += ["amendment conflicts with open package %s (%s overlaps %s)" % (other, ours, theirs)
                 for other, ours, theirs in conflicts.find(root, m.slug)]
    problems += escalation.unapproved_removals(root, m)
    return problems


def advance(root: Path, slug: str, to: str) -> package.Manifest:
    escalation.require_no_dangerous(root, slug)
    m = package.load(root, slug)
    allowed = _allowed(m)
    if to not in allowed:
        hint = " (finish it with mw package finish %s)" % slug if m.state == "approved" else ""
        raise GuardError("cannot move package %s from %s to %s; allowed next: %s"
                         % (slug, m.state, to, ", ".join(allowed) or "none" + hint))
    if to == "approved":
        _refuse(_check_approval(root, m))
        m.approved_spec_sha256 = package.spec_sha256(root, slug)
    m.state = to
    package.save(root, m)
    return m


def amend(root: Path, slug: str, reason: str) -> package.Manifest:
    m = package.load(root, slug)
    if m.state != "approved":
        raise GuardError("only an approved package can be amended; package %s is %s" % (slug, m.state))
    reason = " ".join((reason or "").split())
    if not reason:
        raise GuardError("a reason is required")
    m.state, m.approved_spec_sha256 = "shaping", None
    m.screening = {r: (v if v == "n/a" else "pending") for r, v in m.screening.items()}
    package.save(root, m)
    append_log(root, slug, "Amendment — back to shaping — %s" % reason)
    return m
