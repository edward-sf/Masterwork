"""Canonical amendments, artifact states and document starting points, recorded in the package."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from . import GuardError, canon, escalation, package, project, refs
from .screening import append_log

VALID_STATES = ("present", "not-applicable", "undecided")


def declare_amendment(root: Path, slug: str, ref: str) -> None:
    try:
        parsed = refs.parse(ref)
    except ValueError as exc:
        raise GuardError(str(exc))
    if parsed.kind != "canon":
        raise GuardError("an amendment must be a canon: reference, not %r" % ref)
    if not any(e.file == parsed.path for e in escalation.template_index()):
        raise GuardError("%s is not a canonical artifact: only canonical artifacts can be amended" % parsed.path)
    m = package.load(root, slug)
    package.require_shaping(m)
    escalation.require_no_dangerous(root, slug)
    text = str(parsed)
    if text in m.amends:
        return
    m.amends.append(text)
    if parsed.path not in m.baselines:  # a later section of the same file keeps the first starting point
        m.baselines[parsed.path] = package.document_sha256(root, parsed.path)
    package.save(root, m)


def record_baseline(root: Path, slug: str, file: str) -> None:
    """Take the document as it is now for the starting point of this package's draft of it."""
    if file not in package.document_names():
        raise GuardError("%s is not a project document: name one of %s exactly"
                         % (file, ", ".join(package.document_names())))
    m = package.load(root, slug)
    if m.state not in ("draft", "shaping", "approved", "in-production"):
        raise GuardError("package %s is %s: a starting point is recorded only for an open package"
                         % (slug, m.state))
    m.baselines[file] = package.document_sha256(root, file)
    package.save(root, m)


def _check_human_decision(root: Path, slug: str, file: str, esc_id: Optional[str]) -> None:
    msg = escalation.NEEDS_HUMAN % (file, file)
    if not esc_id:
        raise GuardError(msg)
    esc = next((e for e in package.load(root, slug).escalations if e.id == esc_id), None)
    if esc is None:
        raise GuardError("no escalation %s in package %s" % (esc_id, slug))
    if not escalation.human_settled(esc, file):
        raise GuardError(msg)


def set_state(root: Path, slug: str, file: str, state: str, reason: Optional[str] = None,
              escalation_id: Optional[str] = None) -> None:
    if state not in VALID_STATES:
        raise GuardError("state must be one of: %s" % ", ".join(VALID_STATES))
    trusted = next((e for e in escalation.template_index() if e.file == file), None)
    if trusted is None:
        raise GuardError("%s is not a canonical artifact" % file)
    drafted = package.dir_for(root, slug) / "canon" / "index.md"
    package.require_shaping(package.load(root, slug))
    escalation.require_no_dangerous(root, slug)
    reason = " ".join((reason or "").split())
    if state == "not-applicable":
        if not reason:
            raise GuardError("marking %s not applicable needs a reason" % file)
        if trusted.dangerous:
            _check_human_decision(root, slug, file, escalation_id)
    m = package.load(root, slug)
    privacy_now = m.screening.get("privacy-engineer")
    if file == "PRIVACY.md" and state == "not-applicable" and privacy_now == "flagged":
        raise GuardError("privacy screening is flagged: review the flag before marking PRIVACY.md "
                         "not applicable")
    if not drafted.is_file():
        # A later package that changes an artifact's state amends the index: start from the project's.
        drafted.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(project.index_or_template(root)), str(drafted))
        m.baselines["index.md"] = package.document_sha256(root, "index.md")
        package.save(root, m)
    entries = canon.load_index(drafted)
    target = canon.entry(entries, file)
    target.state = state
    target.reason = reason if state == "not-applicable" else None
    canon.save_index(drafted, entries)
    if file == "PRIVACY.md" and "privacy-engineer" in m.screening:
        if state == "not-applicable":
            m.screening["privacy-engineer"] = "n/a"
        elif privacy_now == "n/a":
            m.screening["privacy-engineer"] = "pending"
        if m.screening["privacy-engineer"] != privacy_now:
            package.save(root, m)
    line = "Artifact state — %s: %s" % (file, state)
    if state == "not-applicable":
        line += " — %s" % reason
    append_log(root, slug, line)
