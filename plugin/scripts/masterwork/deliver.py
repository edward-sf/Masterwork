"""Delivery and abandonment: prepare the package branch, archive the raw records locally."""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from . import GuardError, MasterworkError, approvals, briefs, frontmatter, gitops, package, project, state
from .screening import require_package_branch

DELIVERY_MODES = ("pull-request", "merge-locally")
_ADR_FILE = re.compile(r"^(\d{4})-.*\.md$")


@dataclass
class Result:
    prepared_commit: str
    merged: bool
    merge_commit: Optional[str]
    next_steps: str


def _id_num(rec_id: str) -> int:
    return int(rec_id[2:])


def _require_clean(root: Path) -> None:
    if not gitops.is_clean(root):
        raise GuardError("the working tree has uncommitted changes: commit them first, "
                         "so none of your work is lost")


def _require_delivery_approval(root: Path, m: package.Manifest) -> approvals.Record:
    """Return the approval that must cover the drafts: the delivery approval, or an adoption's package approval."""
    records = approvals.read(root, m.slug)
    pkg = approvals.latest(records, "package")
    internal_fix = m.kind == "bugfix" and m.approved_spec_sha256 is None
    if m.kind == "adoption":
        if pkg is None or pkg.decision != "approved":
            raise GuardError("no human approval: run /masterwork:approve-package %s" % m.slug)
        return pkg
    if internal_fix:
        floor = _id_num(m.amended_after) if m.amended_after else 0
    else:
        if pkg is None or pkg.decision != "approved":
            raise GuardError("no human approval: run /masterwork:approve-package %s" % m.slug)
        floor = _id_num(pkg.id)
    rec = approvals.latest([r for r in records if _id_num(r.id) > floor], "delivery")
    if rec is None or rec.decision != "approved":
        raise GuardError("delivery is not approved: run /masterwork:approve-delivery %s%s"
                         % (m.slug, " (the package was approved again since the last delivery approval)"
                            if approvals.latest(records, "delivery") else ""))
    return rec


def _refuse_symlinks(root: Path, paths: Iterable[Path]) -> None:
    """Refuse a path that is, or lies under, a symbolic link: delivery stays inside the repository."""
    for path in paths:
        current = root
        for part in path.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                raise GuardError("%s is a symbolic link: delivery reads and writes only real files and folders. "
                                 "Replace it with a real one, commit, then deliver again"
                                 % current.relative_to(root))


def _kebab(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _existing_adrs(root: Path) -> Dict[int, Path]:
    found: Dict[int, Path] = {}
    d = project.paths(root).decisions
    if d.is_dir():
        for f in sorted(d.iterdir()):
            m = _ADR_FILE.match(f.name)
            if m:
                n = int(m.group(1))
                if n in found:
                    raise GuardError("decisions %s and %s share the number %04d (parallel packages can "
                                     "collide): renumber one of them, then deliver again"
                                     % (found[n].name, f.name, n))
                found[n] = f
    return found


def _plan_adrs(root: Path, m: package.Manifest) -> Dict[Path, str]:
    """Render every ADR change in memory, validating all drafts before anything is written."""
    drafts = sorted((package.dir_for(root, m.slug) / "adrs").glob("*.md"))
    existing = _existing_adrs(root)
    template = (project.TEMPLATES / "adr.md").read_text(encoding="utf-8")
    t_meta, t_body = frontmatter.split(template, "templates/adr.md")
    texts: Dict[Path, str] = {}      # path -> new text (planned writes)
    by_number: Dict[int, Path] = dict(existing)
    number = max(existing, default=0)
    for draft in drafts:
        meta, body = frontmatter.split(draft.read_text(encoding="utf-8"), "adrs/%s" % draft.name)
        title = " ".join(str(meta.get("title") or "").split())
        if not title:
            raise GuardError("decision draft adrs/%s has no title: add a title to its frontmatter" % draft.name)
        kebab = _kebab(title)
        if not kebab:
            raise GuardError("decision draft adrs/%s: the title needs letters or digits" % draft.name)
        supers = meta.get("supersedes") or []
        if not isinstance(supers, list):
            raise GuardError("decision draft adrs/%s: supersedes must be a list" % draft.name)
        numbers = []
        for s in supers:
            try:
                n = int(str(s))
            except ValueError:
                raise GuardError("decision draft adrs/%s: %r is not a decision number" % (draft.name, s))
            if n not in by_number:
                raise GuardError("decision draft adrs/%s supersedes %04d, which does not exist" % (draft.name, n))
            numbers.append(n)
        number += 1
        target = project.paths(root).decisions / ("%04d-%s.md" % (number, kebab))
        adr_meta = dict(t_meta)
        adr_meta.update({"title": title, "status": str(meta.get("status") or "accepted"),
                         "supersedes": ["%04d" % n for n in numbers]})
        rendered_body = (t_body.replace("{{number}}", "%04d" % number).replace("{{title}}", title)
                         .replace("{{body}}", body.strip("\n")))
        for n in numbers:
            old = by_number[n]
            old_meta, old_body = frontmatter.split(texts.get(old) or old.read_text(encoding="utf-8"), old.name)
            old_meta["status"] = "superseded by %04d" % number
            texts[old] = frontmatter.join(old_meta, old_body)
        texts[target] = frontmatter.join(adr_meta, rendered_body)
        by_number[number] = target
    return texts


def _archive_dest(root: Path, slug: str) -> Path:
    base = project.paths(root).archive
    dest, n = base / slug, 1
    while dest.exists():
        n += 1
        dest = base / ("%s-%d" % (slug, n))
    return dest


def _archive(root: Path, slug: str, final_state: str) -> Path:
    """Copy the package directory to .masterwork/archive/, with the copy's state set."""
    dest = _archive_dest(root, slug)
    try:
        shutil.copytree(str(package.dir_for(root, slug)), str(dest))
        f = dest / "package.md"
        meta, body = frontmatter.split(f.read_text(encoding="utf-8"), "package.md")
        meta["state"] = final_state
        f.write_text(frontmatter.join(meta, body), encoding="utf-8")
    except BaseException:
        shutil.rmtree(str(dest), ignore_errors=True)
        raise
    return dest


def _restore(root: Path, archive: Optional[Path], written: Optional[List[Path]] = None) -> None:
    """Return the working tree to HEAD. It was verified clean, so nothing of the user's is touched.

    Only the files deliver itself wrote are cleaned; never a repo-wide clean, which would delete
    local-only data such as .masterwork/ wherever it is not ignored.
    """
    try:
        gitops.run(root, "reset", "-q", "--hard", "HEAD")
        mine = [p for p in (written or []) if ".masterwork" not in p.relative_to(root).parts]
        if mine:
            gitops.run(root, "clean", "-fdq", "--", *[str(p) for p in mine])
    except MasterworkError:
        pass
    if archive is not None:
        shutil.rmtree(str(archive), ignore_errors=True)


def _config(root: Path) -> dict:
    cfg = project.load_config(root)
    mode = cfg.get("delivery", "pull-request")
    if mode not in DELIVERY_MODES:
        raise GuardError("masterwork/config.yaml: delivery must be one of %s, not %r"
                         % (", ".join(DELIVERY_MODES), mode))
    return cfg


def deliver(root: Path, slug: str) -> Result:
    require_package_branch(root, slug)
    _require_clean(root)
    cfg = _config(root)
    from . import escalation
    escalation.sync_resolutions(root, slug)
    m = package.load(root, slug)
    if m.state not in ("approved", "in_production"):
        raise GuardError("package %s is %s: only an approved or in-production package can be delivered"
                         % (slug, m.state))
    if not (m.kind == "bugfix" and m.approved_spec_sha256 is None):
        state.assert_spec_frozen(root, m)
    open_esc = [e.id for e in m.escalations if e.status == "open"]
    if open_esc:
        raise GuardError("open escalation %s must be settled before delivery" % ", ".join(open_esc))
    approval = _require_delivery_approval(root, m)
    p = project.paths(root)
    pdir = package.dir_for(root, slug)
    canon_drafts = sorted((pdir / "canon").glob("*.md"))
    _refuse_symlinks(root, [pdir / "canon", pdir / "adrs", *canon_drafts, *sorted((pdir / "adrs").glob("*.md"))])
    if approval.delivery_sha256 != package.delivery_sha256(root, slug):
        raise GuardError("%s approval %s does not cover the package's canon/ and adrs/ drafts as they are "
                         "now: review them, then run /masterwork:approve-%s %s again"
                         % (approval.gate, approval.id, approval.gate, slug))
    removals = escalation.unapproved_removals(root, m)
    if removals:
        raise GuardError("%s. First run /masterwork:amend-package %s, because escalations open only while "
                         "a package is being shaped" % ("; ".join(removals), slug))
    merge_locally = cfg.get("delivery", "pull-request") == "merge-locally"
    if merge_locally and not gitops.branch_exists(root, m.base):
        raise GuardError("base branch %s does not exist" % m.base)
    adr_texts = _plan_adrs(root, m)  # validates every draft before anything is written
    _refuse_symlinks(root, [*(p.canon / f.name for f in canon_drafts), *sorted(adr_texts)])

    branch = package.BRANCH_PREFIX + slug
    archive: Optional[Path] = None
    changed: List[Path] = []
    try:
        for f in canon_drafts:
            dest = p.canon / f.name
            dest.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
            changed.append(dest)
        for path, text in sorted(adr_texts.items()):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            changed.append(path)
        if cfg.get("archive_delivered", True):
            archive = _archive(root, slug, "delivered")
        shutil.rmtree(str(pdir))
        prepared = gitops.commit_paths(root, changed + [pdir], "%s %s" % (package.DELIVERY_PREFIX, slug))
    except BaseException:
        _restore(root, archive, changed)
        raise

    if not merge_locally:
        return Result(prepared, False, None,
                      "Push %s, open a pull request into %s, and merge it through your normal process."
                      % (branch, m.base))
    # The opt-in path, and the only one that commits to a base branch.
    gitops.checkout(root, m.base)
    try:
        gitops.run(root, "merge", "--squash", branch)
        gitops.run(root, "commit", "--allow-empty", "-m", "masterwork: deliver %s — %s" % (slug, m.title))
    except BaseException:
        _restore(root, None)
        gitops.checkout(root, branch)
        raise
    merge_commit = gitops.rev(root, "HEAD")
    gitops.run(root, "branch", "-D", branch)
    return Result(prepared, True, merge_commit,
                  "Delivered %s into %s as one commit; branch %s is deleted." % (slug, m.base, branch))


def abandon(root: Path, slug: str) -> Optional[str]:
    """Archive and delete the package branch. Returns a warning to show, if any."""
    require_package_branch(root, slug)
    _require_clean(root)
    m = package.load(root, slug)
    rec = approvals.latest(approvals.read(root, slug), "abandon")
    if rec is None or rec.decision != "abandoned":
        raise GuardError("abandoning is not approved: run /masterwork:abandon-package %s" % slug)
    if not gitops.branch_exists(root, m.base):
        raise GuardError("base branch %s does not exist" % m.base)
    # Resolve the brief before any destructive step: once the branch is gone, a missing brief
    # must not turn a completed abandon into a refusal.
    brief_found = bool(m.brief) and any(b.id == m.brief for b in briefs.list_all(root))
    archive: Optional[Path] = None
    if project.load_config(root).get("archive_delivered", True):
        archive = _archive(root, slug, "abandoned")
    try:
        gitops.checkout(root, m.base)
        gitops.run(root, "branch", "-D", package.BRANCH_PREFIX + slug)
    except BaseException:
        if archive is not None:
            shutil.rmtree(str(archive), ignore_errors=True)
        raise
    if m.brief:
        if not brief_found:
            return "warning: brief %s not found; its status was not updated" % m.brief
        try:
            briefs.set_status(root, m.brief, "proposed")
        except GuardError:
            return "warning: brief %s not found; its status was not updated" % m.brief
    return None
