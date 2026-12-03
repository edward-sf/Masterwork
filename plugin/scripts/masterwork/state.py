"""The package state machine: every transition is checked here, in code."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from . import GuardError, MasterworkError, conflicts, drafts, escalation, package, plan, project, screening
from .package import STATES  # noqa: F401  (the states are defined beside the manifest that holds one)
from .screening import append_log

AMENDABLE = ("approved", "in-production")
# What an amend keeps of the production record (B-0021): where the run began, the key for its line hashes, the
# count of text that tried to give instructions, and whether a closer security review began and has not passed.
# Everything else (what sent work back, the person's words, the other counts, the tasks and the gates) is cleared,
# so nothing from an earlier plan reaches a new task. Only `mw production start` reads what is kept, and it uses
# only what is in the form `mw` writes.
KEPT_BY_AMEND = ("start", "salt", "noticed", "closer_due")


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


def _refused_move(m: package.Manifest, to: str, allowed: Tuple[str, ...]) -> str:
    """Why a package cannot move to `to`, and the way on. For an approved package the way on follows what approval
    recorded (whether there was a plan), never whether a plan file is there now."""
    if m.state == "approved":
        build = ("Build it with /masterwork:build-package, or start it by hand with mw production start %s."
                 % m.slug if m.approved_plan_sha256 is not None
                 else "Build it with your own tools, then run mw package finish %s." % m.slug)
        return ("cannot move package %s from approved to %r: an approved package has no next state here. %s To "
                "change what was agreed, run mw package amend %s --reason '<why>'." % (m.slug, to, build, m.slug))
    if m.state == "in-production":
        return ("cannot move package %s from in-production to %r: it is being built. Carry on with "
                "/masterwork:build-package, and run mw package finish %s once production is complete."
                % (m.slug, to, m.slug))
    return "cannot move package %s from %s to %r; allowed next: %s" % (m.slug, m.state, to,
                                                                       ", ".join(allowed) or "none")


def _disagreement(m: package.Manifest, e: package.Escalation) -> str:
    """An open disagreement, with the one command that closes it: settled by its owner if internal, else the
    human's answer recorded."""
    if e.klass == "internal":
        return ("disagreement %s is still open. Have the Role that owns it settle it with mw escalation settle %s %s "
                "--owner-role <role-id> --decision '<decision>'" % (e.id, m.slug, e.id))
    return ("disagreement %s is still open. Record the human's answer with mw escalation resolve %s %s --decision "
            "'<the answer>'" % (e.id, m.slug, e.id))


def _screen(m: package.Manifest, role: str) -> str:
    if m.screening[role] == "flagged":  # a flagged screen is cleared only by its full review
        return ("%s flagged package %s. After its full review, record it with mw screening reviewed %s %s '<note>'"
                % (role, m.slug, m.slug, role))
    return ("%s has not screened package %s. Record its screen with mw screening record %s %s <clear or flagged> "
            "'<note>'" % (role, m.slug, m.slug, role))


def _undecided(root: Path, m: package.Manifest) -> List[str]:
    """One line for each way an undecided document can be marked, each with its one command. A dangerous document
    is offered only as present: leaving it out needs the human's answer first."""
    dangerous = {e.file for e in escalation.template_index() if e.dangerous}
    known = package.document_names()  # the drafted index can be edited by hand: only a document's own name is shown
    lines = []
    for e in escalation.effective_index(root, m.slug):
        if e.state != "undecided" or e.file not in known:
            continue
        lines.append("project document %s is undecided. Mark it present with mw canon set-state %s %s present"
                     % (e.file, m.slug, e.file))
        if e.file not in dangerous:
            lines.append("project document %s is undecided. If it does not apply, mark it with mw canon set-state %s "
                         "%s not-applicable --reason '<why>'" % (e.file, m.slug, e.file))
    return lines


def _linked_drafts(root: Path, slug: str) -> List[str]:
    """A link on the package's `canon/` or `adrs/` path: finishing refuses one, so approval says so first."""
    lines = []
    for folder in drafts.FOLDERS:
        link = project.symlink_on_path(root, package.dir_for(root, slug) / folder)
        if link is not None:
            lines.append("%s is a symbolic link, or sits under one. Masterwork writes only real files inside the "
                         "project. Replace it with a real file or folder." % link.relative_to(root).as_posix())
    return lines


def _plan_read(root: Path, m: package.Manifest) -> List[str]:
    """The plan's security read, when the plan can be read; one that cannot be read is listed with the plan's own
    problems instead."""
    try:
        unread = screening.plan_read_problem(root, m)  # a plan is agreed only as the Security Engineer read it
    except MasterworkError:
        return []
    return [unread] if unread else []


def _check_approval(root: Path, m: package.Manifest) -> Tuple[List[str], plan.Report]:
    """Every reason the package cannot be approved yet, in a fixed order, and the plan's own problems."""
    problems = [_disagreement(m, e) for e in m.escalations if e.status == "open"]
    problems += [_screen(m, r) for r in screening.outstanding(m)]
    linked = _linked_drafts(root, m.slug)
    if m.kind == "adoption" and not linked:  # nothing is read through a link
        problems += _undecided(root, m)
    problems += ["this package and open package %s both change the same part of a document (%s overlaps %s). "
                 "Finish or abandon one of the two with mw package finish or mw package abandon, then run the "
                 "command above again." % (other, ours, theirs)
                 for other, ours, theirs in conflicts.find(root, m.slug)]
    stray = drafts.stray_problem(root, m.slug, listed=True)
    problems += ([stray] if stray else []) + linked
    if not linked:
        problems += escalation.unapproved_removals(root, m)
    problems += _plan_read(root, m)
    return problems, plan.examine(root, m.slug)


def _approval_refusal(root: Path, slug: str, problems: List[str], report: plan.Report) -> GuardError:
    """One refusal for every problem: the whole count and the command to run again, then one problem to a line,
    the plan's own last and each with the plan's path, at most MAX_LISTED in all, then how many more."""
    total = len(problems) + report.total
    count = "this problem" if total == 1 else "these %d problems" % total
    lines = (problems + plan.listed(plan.rel(root, plan.path(root, slug)), report))[:plan.MAX_LISTED]
    out = ["package %s cannot be approved yet. Fix %s, then run mw package advance %s approved again:"
           % (slug, count, slug)] + ["  - %s" % line for line in lines]
    if total > len(lines):  # not marked as a list item, so it is not read as one more problem to fix
        out.append("  and %d more problem%s, not listed" % (total - len(lines), "" if total - len(lines) == 1 else "s"))
    return GuardError("\n".join(out))


def advance(root: Path, slug: str, to: str) -> package.Manifest:
    escalation.require_no_dangerous(root, slug)
    m = package.load(root, slug)
    allowed = _allowed(m)
    if to not in allowed:
        raise GuardError(_refused_move(m, to, allowed))
    if to == "approved":
        problems, report = _check_approval(root, m)
        if problems or report.total:
            raise _approval_refusal(root, slug, problems, report)
        found = plan.load(root, slug)  # checked above; refused here only if the plan changed meanwhile
        for format_id in (sorted({t.format for t in found.tasks} | {plan.CLOSING}) if found else ()):
            plan.load_format(format_id)
        m.approved_spec_sha256 = package.spec_sha256(root, slug)
        m.approved_plan_sha256 = plan.sha256(root, slug)  # None records that there was no plan
    m.state = to
    package.save(root, m)
    return m


def amend(root: Path, slug: str, reason: str) -> package.Manifest:
    m = package.load(root, slug)
    if m.state not in AMENDABLE:
        raise GuardError("package %s is %s, so there is nothing to amend: it can still be changed. mw package status "
                         "%s shows where it stands." % (slug, m.state, slug))
    reason = " ".join((reason or "").split())
    if not reason:
        raise GuardError("a reason is required. Add --reason '<why>'.")
    m.state, m.approved_spec_sha256, m.approved_plan_sha256 = "shaping", None, None
    # last_step is kept too: a file left from this run can never satisfy a later one
    m.production = {key: m.production[key] for key in KEPT_BY_AMEND if key in m.production}
    m.plan_read = None  # like screening: whatever is agreed next is read again
    m.screening = {r: (v if v == "n/a" else "pending") for r, v in m.screening.items()}
    package.save(root, m)
    append_log(root, slug, "Amendment — back to shaping — %s" % reason)
    return m
