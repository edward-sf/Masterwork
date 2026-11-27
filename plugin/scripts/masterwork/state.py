"""The package state machine: every transition is checked here, in code."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from . import GuardError, conflicts, escalation, gitops, package, screening
from .screening import append_log, require_package_branch

STATES = ("draft", "shaping", "approved", "in_production", "delivered", "archived", "abandoned", "superseded")


def _allowed(m: package.Manifest) -> Tuple[str, ...]:
    if m.state == "draft":
        return ("shaping", "in_production") if m.kind == "bugfix" else ("shaping",)
    return {"shaping": ("approved",), "approved": ("in_production",)}.get(m.state, ())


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
    if m.kind in ("adoption", "greenfield"):
        problems += ["artifact %s is undecided: mark it present or not-applicable" % e.file
                     for e in escalation.effective_index(root, m.slug) if e.state == "undecided"]
    problems += ["amendment conflicts with open package %s (%s overlaps %s)" % (other, ours, theirs)
                 for other, ours, theirs in conflicts.find(root, m.slug)]
    problems += escalation.unapproved_removals(root, m)
    return problems


def _check_bugfix_start(m: package.Manifest) -> List[str]:
    problems = _open_and_screening(m)
    problems += ["escalation %s is %s, not internal: a bug fix cannot skip approval" % (e.id, e.klass)
                 for e in m.escalations if e.klass != "internal"]
    return problems


def advance(root: Path, slug: str, to: str) -> package.Manifest:
    require_package_branch(root, slug)
    escalation.require_no_dangerous(root, slug)
    m = package.load(root, slug)
    allowed = _allowed(m)
    if to not in allowed:
        problem = ("cannot move package %s from %s to %s; allowed next: %s"
                   % (slug, m.state, to, ", ".join(allowed) or "none (use Masterwork's delivery commands)"))
        if m.kind == "adoption" and to == "approved" and m.state in ("approved", "in_production"):
            # An adoption approved again, after its drafts changed, has nothing to advance.
            problem += ". An adoption that is already approved goes on to delivery: mw package deliver %s" % slug
        raise GuardError(problem)
    before = m.state
    if to == "approved":
        _refuse(_check_approval(root, m))
        m.approved_spec_sha256 = package.spec_sha256(root, slug)
    elif before == "draft" and to == "in_production":
        _refuse(_check_bugfix_start(m))
    elif to == "in_production":
        assert_spec_frozen(root, m)
    m.state = to
    package.save(root, m)
    gitops.commit_paths(root, [package.dir_for(root, slug) / "package.md"],
                        "masterwork: %s advance %s → %s" % (slug, before, to))
    return m


def amend(root: Path, slug: str, reason: str) -> package.Manifest:
    require_package_branch(root, slug)
    m = package.load(root, slug)
    if m.state not in ("approved", "in_production"):
        raise GuardError("only an approved or in-production package can be amended; package %s is %s"
                         % (slug, m.state))
    reason = " ".join((reason or "").split())
    if not reason:
        raise GuardError("a reason is required")
    m.state, m.approved_spec_sha256 = "shaping", None
    m.screening = {r: (v if v == "n/a" else "pending") for r, v in m.screening.items()}
    package.save(root, m)
    log = append_log(root, slug, "Amendment — back to shaping — %s" % reason)
    gitops.commit_paths(root, [package.dir_for(root, slug) / "package.md", log], "masterwork: %s amend" % slug)
    return m
