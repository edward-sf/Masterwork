"""The package state machine: every transition is checked here, in code."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from . import GuardError, conflicts, escalation, package, plan, screening
from .screening import append_log

STATES = ("draft", "shaping", "approved", "in-production", "finished", "abandoned")
AMENDABLE = ("approved", "in-production")


def _allowed(m: package.Manifest) -> Tuple[str, ...]:
    # in-production is entered only by mw production start; finished and abandoned are reached only by
    # mw package finish and abandon, which archive the package
    return {"draft": ("shaping",), "shaping": ("approved",)}.get(m.state, ())


def assert_spec_frozen(root: Path, m: package.Manifest) -> None:
    if m.approved_spec_sha256 is None or m.approved_spec_sha256 != package.spec_sha256(root, m.slug):
        raise GuardError("spec.md changed since approval: amend the package with "
                         "mw package amend %s --reason '<why>'" % m.slug)


def assert_plan_frozen(root: Path, m: package.Manifest) -> None:
    """Refuse when the plan is not what approval recorded: edited, deleted, or added afterwards.

    Whether a package has a plan is decided by what approval recorded, never by whether the file exists now.
    """
    now, then = plan.sha256(root, m.slug), m.approved_plan_sha256
    if now == then:
        return
    amend_it = "amend the package with mw package amend %s --reason '<why>' and get the spec approved again" % m.slug
    if then is None:
        raise GuardError("%s was not there when the spec was approved, so it was added afterwards. Remove it, or "
                         "%s with the plan." % (plan.PLAN_FILE, amend_it))
    if now is None:
        raise GuardError("%s was there when the spec was approved, but it is gone. Put it back as it was, or "
                         "%s without a plan." % (plan.PLAN_FILE, amend_it))
    raise GuardError("%s changed since the spec was approved. Put it back as it was, or %s."
                     % (plan.PLAN_FILE, amend_it))


def _hint(m: package.Manifest) -> str:
    if m.state == "approved":
        return (" (start production with mw production start %s if it has a plan, or finish it with "
                "mw package finish %s)" % (m.slug, m.slug))
    if m.state == "in-production":
        return " (finish it with mw package finish %s once production is complete)" % m.slug
    return ""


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
    unread = screening.plan_read_problem(root, m)  # a plan is agreed only as the Security Engineer read it
    if unread:
        problems.append(unread)
    return problems


def advance(root: Path, slug: str, to: str) -> package.Manifest:
    escalation.require_no_dangerous(root, slug)
    m = package.load(root, slug)
    allowed = _allowed(m)
    if to not in allowed:
        raise GuardError("cannot move package %s from %s to %s; allowed next: %s"
                         % (slug, m.state, to, ", ".join(allowed) or "none" + _hint(m)))
    if to == "approved":
        _refuse(_check_approval(root, m))
        found = plan.load(root, slug)  # a plan with problems is refused here, every problem at once
        for format_id in sorted({t.format for t in found.tasks} | {plan.CLOSING}) if found else ():
            plan.load_format(format_id)
        m.approved_spec_sha256 = package.spec_sha256(root, slug)
        m.approved_plan_sha256 = plan.sha256(root, slug)  # None records that there was no plan
    m.state = to
    package.save(root, m)
    return m


def amend(root: Path, slug: str, reason: str) -> package.Manifest:
    m = package.load(root, slug)
    if m.state not in AMENDABLE:
        raise GuardError("only an approved package can be amended; package %s is %s" % (slug, m.state))
    reason = " ".join((reason or "").split())
    if not reason:
        raise GuardError("a reason is required")
    m.state, m.approved_spec_sha256, m.approved_plan_sha256 = "shaping", None, None
    m.production = {}  # last_step is kept: a file left from this run can never satisfy a later one
    m.plan_read = None  # like screening: whatever is agreed next is read again
    m.screening = {r: (v if v == "n/a" else "pending") for r, v in m.screening.items()}
    package.save(root, m)
    append_log(root, slug, "Amendment — back to shaping — %s" % reason)
    return m
