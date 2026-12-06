"""Canonical amendments, artifact states and document starting points, recorded in the package."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from . import GuardError, canon, escalation, package, project, refs
from .screening import append_log

VALID_STATES = ("present", "not-applicable", "undecided")


def declare_amendment(root: Path, slug: str, ref: str) -> None:
    if not refs.printable(ref):  # never recorded: the manifest would no longer be in the form mw reads
        raise GuardError("%r holds a character that does not print, so it cannot be recorded. Write the reference in "
                         "plain characters with mw canon amend %s canon:<FILE>#<section>" % (ref, slug))
    try:
        parsed = refs.parse(ref)
    except ValueError as exc:
        raise GuardError(str(exc))
    if parsed.kind != "canon":
        raise GuardError("an amendment must name a section of a project document, not %r. Name it as in mw canon "
                         "amend %s canon:PRODUCT.md#scope." % (ref, slug))
    if not any(e.file == parsed.path for e in escalation.template_index()):
        raise GuardError("%r is not a project document, so it cannot be amended. Name one of %s exactly, as in mw "
                         "canon amend %s canon:PRODUCT.md#scope."
                         % (parsed.path, ", ".join(e.file for e in escalation.template_index()), slug))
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
        raise GuardError("%r is not a project document. Name one of %s exactly, with mw canon baseline %s <file>."
                         % (file, ", ".join(package.document_names()), slug))
    m = package.load(root, slug)
    if m.state not in ("draft", "shaping", "approved", "in-production"):
        raise GuardError("package %s is %s, and a starting point is recorded only for an open package. mw package "
                         "status %s shows where it stands." % (slug, m.state, slug))
    m.baselines[file] = package.document_sha256(root, file)
    package.save(root, m)


def _read(root: Path, index: Path) -> bytes:
    """An index's bytes: the plugin's template as it ships, or a file in the project, never through a link."""
    if index == project.TEMPLATES / "canon" / "index.md":
        return index.read_bytes()
    try:
        return project.read_bounded(root, index)
    except project.Unreadable as exc:
        shown = index.relative_to(root).as_posix()
        if exc.reason == "link":
            raise project.refuse_unwritable(root, project.Unwritable("link", project.symlink_on_path(root, index)
                                                                     or index))
        if exc.reason == "not-regular":
            raise project.refuse_unwritable(root, project.Unwritable("not-regular", index))
        if exc.reason == "not-utf8":
            raise GuardError("%s is not valid UTF-8 text. Save it as plain text, then run the same command again."
                             % shown)
        raise GuardError("%s could not be read: it is missing or larger than 256 KiB. Restore it, then run the "
                         "same command again." % shown)


def _write(root: Path, index: Path, data: bytes, make_folder: bool = False) -> None:
    """Write a package's drafted index, never through a link."""
    try:
        if make_folder:
            project.make_own_dir(root, index.parent)
        project.write_own(root, index, data)
    except project.Unwritable as exc:
        raise project.refuse_unwritable(root, exc)


def _check_human_decision(root: Path, slug: str, file: str, esc_id: Optional[str]) -> None:
    msg = escalation.NEEDS_HUMAN % (file, file)
    if not esc_id:
        raise GuardError(msg)
    esc = next((e for e in package.load(root, slug).escalations if e.id == esc_id), None)
    if esc is None:
        raise GuardError("no disagreement %r in package %s. mw package status %s lists the open ones."
                         % (esc_id, slug, slug))
    if not escalation.human_settled(esc, file):
        raise GuardError(msg)


def set_state(root: Path, slug: str, file: str, state: str, reason: Optional[str] = None,
              escalation_id: Optional[str] = None) -> None:
    if state not in VALID_STATES:
        raise GuardError("state must be one of: %s" % ", ".join(VALID_STATES))
    trusted = next((e for e in escalation.template_index() if e.file == file), None)
    if trusted is None:
        raise GuardError("%r is not a project document. Name one of %s exactly, with mw canon set-state %s <file> "
                         "%s." % (file, ", ".join(e.file for e in escalation.template_index()), slug, state))
    drafted = package.dir_for(root, slug) / "canon" / "index.md"
    package.require_shaping(package.load(root, slug))
    escalation.require_no_dangerous(root, slug)
    reason = " ".join((reason or "").split())
    if state == "not-applicable":
        if not reason:
            raise GuardError("marking %s not applicable needs a reason. Add --reason '<why>'." % file)
        if trusted.dangerous:
            _check_human_decision(root, slug, file, escalation_id)
    m = package.load(root, slug)
    privacy_now = m.screening.get("privacy-engineer")
    if file == "PRIVACY.md" and state == "not-applicable" and privacy_now == "flagged":
        raise GuardError("privacy screening is flagged: review the flag before marking PRIVACY.md not applicable. "
                         "After the full review, record it with mw screening reviewed %s privacy-engineer '<note>'."
                         % slug)
    if not os.path.lexists(str(drafted)):  # a dangling link counts as there, and is refused below
        # A later package that changes an artifact's state amends the index: start from the project's.
        _write(root, drafted, _read(root, project.index_or_template(root)), make_folder=True)
        m.baselines["index.md"] = package.document_sha256(root, "index.md")
        package.save(root, m)
    text = _read(root, drafted).decode("utf-8")
    entries = canon.parse_index(text, "masterwork/canon/index.md")
    target = canon.entry(entries, file)
    target.state = state
    target.reason = reason if state == "not-applicable" else None
    _write(root, drafted, canon.render_index(text, entries).encode("utf-8"))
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
