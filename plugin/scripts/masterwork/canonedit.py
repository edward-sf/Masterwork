"""Canonical amendments and artifact states, edited on the package's own branch."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from . import GuardError, approvals, canon, escalation, gitops, package, project, refs
from .screening import append_log, require_package_branch

VALID_STATES = ("present", "not-applicable", "undecided")


def declare_amendment(root: Path, slug: str, ref: str) -> None:
    require_package_branch(root, slug)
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
    package.save(root, m)
    gitops.commit_paths(root, [package.dir_for(root, slug) / "package.md"],
                        "masterwork: %s declare amendment" % slug)


def _check_human_decision(root: Path, slug: str, file: str, esc_id: Optional[str]) -> None:
    msg = ("marking %s not applicable is a dangerous decision and requires a human decision: "
           "open an escalation on canon:%s and have the human resolve it" % (file, file))
    if not esc_id:
        raise GuardError(msg)
    escalation.sync_resolutions(root, slug)
    esc = next((e for e in package.load(root, slug).escalations if e.id == esc_id), None)
    if esc is None:
        raise GuardError("no escalation %s in package %s" % (esc_id, slug))
    if esc.klass != "dangerous" or "canon:%s" % file not in esc.artifacts or esc.status != "resolved":
        raise GuardError(msg)
    after = int(esc.opened_after[2:]) if esc.opened_after else 0
    gate = "escalation:%s" % esc_id
    if not any(r.gate == gate and int(r.id[2:]) > after for r in approvals.read(root, slug)):
        raise GuardError(msg)


def set_state(root: Path, slug: str, file: str, state: str, reason: Optional[str] = None,
              escalation_id: Optional[str] = None) -> None:
    require_package_branch(root, slug)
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
        shutil.copyfile(str(project.paths(root).index), str(drafted))
    entries = canon.load_index(drafted)
    target = canon.entry(entries, file)
    target.state = state
    target.reason = reason if state == "not-applicable" else None
    canon.save_index(drafted, entries)
    paths = [drafted]
    if file == "PRIVACY.md" and "privacy-engineer" in m.screening:
        if state == "not-applicable":
            m.screening["privacy-engineer"] = "n/a"
        elif privacy_now == "n/a":
            m.screening["privacy-engineer"] = "pending"
        if m.screening["privacy-engineer"] != privacy_now:
            package.save(root, m)
            paths.append(package.dir_for(root, slug) / "package.md")
    line = "Artifact state — %s: %s" % (file, state)
    if state == "not-applicable":
        line += " — %s" % reason
    paths.append(append_log(root, slug, line))
    gitops.commit_paths(root, paths, "masterwork: %s set %s %s" % (slug, file, state))
