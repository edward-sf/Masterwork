"""Finishing and abandonment: write the drafts into the project and archive the package.

Nothing here touches git. What finish writes is left in the working tree for the user to review.
"""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from . import GuardError, MasterworkError, briefs, escalation, frontmatter, package, project, state

_ADR_FILE = re.compile(r"^(\d{4})-.*\.md$")


@dataclass
class Result:
    written: List[Path]
    archive: Path


def _refuse_symlinks(root: Path, paths: Iterable[Path]) -> None:
    """Refuse a path that is, or lies under, a symbolic link: finishing stays inside the project."""
    for path in paths:
        current = root
        for part in path.relative_to(root).parts:
            current = current / part
            if current.is_symlink():
                raise GuardError("%s is a symbolic link: finishing reads and writes only real files and folders; "
                                 "replace it with a real file or folder, then ask to finish again"
                                 % current.relative_to(root))


def _refuse_changed(root: Path, m: package.Manifest, drafts: Iterable[Path]) -> None:
    """Refuse to replace a document that no longer is what this package's draft of it started from.

    A draft with no recorded starting point may only create a document.
    """
    known, problems = package.document_names(), []
    for name in (f.name for f in drafts):
        if package.document_sha256(root, name) == m.baselines.get(name):  # unrecorded means absent
            continue
        if name in known:
            problems.append("masterwork/canon/%s changed since this package's draft of it was started. Have its "
                            "owning Role redo the draft on top of the current document, show the human, then run "
                            "mw canon baseline %s %s" % (name, m.slug, name))
        else:
            problems.append("masterwork/canon/%s is not a project document, so a draft cannot replace it: remove "
                            "%s, then ask to finish again"
                            % (name, (package.dir_for(root, m.slug) / "canon" / name).relative_to(root).as_posix()))
    if problems:
        raise GuardError("; ".join(problems))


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
                                     "collide): renumber one of them, then ask to finish again"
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
    project.ensure_local(root)
    base = project.paths(root).archive
    dest, n = base / slug, 1
    while dest.exists():
        n += 1
        dest = base / ("%s-%d" % (slug, n))
    return dest


def _archive(root: Path, slug: str, final_state: str) -> Path:
    """Move the package folder to .masterwork/archive/ and set the archived copy's state.

    On any failure the package folder is put back where it was.
    """
    source, dest = package.dir_for(root, slug), _archive_dest(root, slug)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(dest))
    f = dest / "package.md"
    original: Optional[bytes] = None
    try:
        original = f.read_bytes()
        meta, body = frontmatter.split(original.decode("utf-8"), "package.md")
        meta["state"] = final_state
        f.write_text(frontmatter.join(meta, body), encoding="utf-8")
    except BaseException:
        try:
            if original is not None:
                f.write_bytes(original)
        finally:
            shutil.move(str(dest), str(source))
        raise
    return dest


def _put_back(root: Path, before: Dict[Path, Optional[bytes]]) -> List[str]:
    """Restore every file finish touched; returns the ones that could not be restored."""
    failed = []
    for path, old in before.items():
        try:
            if old is not None:
                path.write_bytes(old)
            elif path.exists():
                path.unlink()
        except OSError:
            failed.append(path.relative_to(root).as_posix())
    return failed


def finish(root: Path, slug: str) -> Result:
    """Copy the approved package's drafts into the project and archive the package.

    Either every file is written and the package archived, or the files are put back and the package
    stays open.
    """
    m = package.load(root, slug)
    if m.state != "approved":
        raise GuardError("package %s is %s: only an approved package can be finished" % (slug, m.state))
    state.assert_spec_frozen(root, m)
    open_esc = [e.id for e in m.escalations if e.status == "open"]
    if open_esc:
        raise GuardError("open escalation %s must be settled before finishing" % ", ".join(open_esc))
    p = project.paths(root)
    pdir = package.dir_for(root, slug)
    canon_drafts = sorted((pdir / "canon").glob("*.md"))
    _refuse_symlinks(root, [pdir / "canon", pdir / "adrs", *canon_drafts, *sorted((pdir / "adrs").glob("*.md"))])
    removals = escalation.unapproved_removals(root, m)
    if removals:
        raise GuardError("%s. First run mw package amend %s --reason '<why>', because escalations open only "
                         "while a package is being shaped" % ("; ".join(removals), slug))
    adr_texts = _plan_adrs(root, m)  # validates every draft before anything is written
    first = bool(canon_drafts or adr_texts) and not project.is_initialized(root)
    setup = [p.config, p.index, p.decisions] if first else []
    _refuse_symlinks(root, [*setup, *(p.canon / f.name for f in canon_drafts), *sorted(adr_texts)])
    _refuse_changed(root, m, canon_drafts)  # after the link check, so no link is read through

    before: Dict[Path, Optional[bytes]] = {}  # every file about to be written, in order, with its old bytes

    def keep(path: Path) -> None:
        if path not in before:
            before[path] = path.read_bytes() if path.exists() else None

    try:
        if first:
            keep(p.config)
            if not p.index.exists():
                keep(p.index)
            project.scaffold(root)
        for f in canon_drafts:
            dest = p.canon / f.name
            keep(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        for path, text in sorted(adr_texts.items()):
            keep(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        archive = _archive(root, slug, "finished")
    except BaseException as exc:
        failed = _put_back(root, before)
        if failed:
            raise MasterworkError("finishing failed (%s), and these files could not be put back: %s"
                                  % (exc, ", ".join(failed))) from exc
        raise
    package.clear_current(root, slug)
    return Result(list(before), archive)


def abandon(root: Path, slug: str) -> Optional[str]:
    """Archive the package. Returns a warning to show, if any."""
    m = package.load(root, slug)
    # Resolve the brief before the package moves: a missing brief must not turn a completed abandon
    # into a refusal.
    brief_found = bool(m.brief) and any(b.id == m.brief for b in briefs.list_all(root))
    _archive(root, slug, "abandoned")
    package.clear_current(root, slug)
    if m.brief:
        if not brief_found:
            return "warning: brief %s not found; its status was not updated" % m.brief
        try:
            briefs.set_status(root, m.brief, "proposed")
        except GuardError:
            return "warning: brief %s not found; its status was not updated" % m.brief
    return None
