"""Finishing and abandonment: write the drafts into the project and archive the package.

Nothing here touches git. What finish writes is left in the working tree for the user to review.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from . import (GuardError, MasterworkError, briefs, drafts, escalation, frontmatter, package, production, project,
               refs, state, yamlsub)

_ADR_FILE = re.compile(r"^(\d{4})-.*\.md$")


@dataclass
class Result:
    written: List[Path]
    archive: Path


def _refuse_changed(root: Path, m: package.Manifest, drafts: Iterable[Path]) -> None:
    """Refuse to replace a document that no longer is what this package's draft of it started from.

    A draft with no recorded starting point may only create a document.
    """
    known, problems = package.document_names(), []
    # Only a project document's draft is compared: a file of any other name was refused before this, counted and
    # never named (`drafts.strays`), so no name chosen by someone else reaches a refusal.
    for name in (f.name for f in drafts if f.name in known):
        if package.document_sha256(root, name) == m.baselines.get(name):  # unrecorded means absent
            continue
        problems.append("masterwork/canon/%s changed since this package's draft of it was started. Have its "
                        "owning Role redo the draft on top of the current document, show the human, then run "
                        "mw canon baseline %s %s" % (name, m.slug, name))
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
                    raise GuardError("decisions %s and %s in masterwork/canon/decisions/ share the number %04d "
                                     "(parallel packages can collide): renumber one of them, then ask to finish "
                                     "again" % (found[n].name, f.name, n))
                found[n] = f
    return found


def _plan_adrs(root: Path, m: package.Manifest, texts: Dict[str, bytes]) -> Dict[Path, str]:
    """Render every ADR change in memory, validating all drafts before anything is written.

    `texts` holds the drafts as `drafts.take` read and checked them: each is read once, and what is written is
    exactly what was checked.
    """
    adr_drafts = sorted(rel for rel in texts if rel.startswith("adrs/"))
    existing = _existing_adrs(root)
    template = (project.TEMPLATES / "adr.md").read_text(encoding="utf-8")
    t_meta, t_body = frontmatter.split(template, "templates/adr.md")
    planned: Dict[Path, str] = {}    # path -> new text (planned writes)
    by_number: Dict[int, Path] = dict(existing)
    number = max(existing, default=0)
    for rel in adr_drafts:
        name = drafts.shown(rel) or drafts.UNSHOWN  # a name written by a Role carries no text into the session
        try:
            meta, body = frontmatter.split(texts[rel].decode("utf-8"), rel)
        except yamlsub.YamlSubsetError as exc:  # the parser's own message can quote the draft: the line only
            raise GuardError("decision draft adrs/%s: its header could not be read (line %d); fix it, then run the "
                             "command again" % (name, exc.line))
        title = " ".join(str(meta.get("title") or "").split())
        if not title:
            raise GuardError("decision draft adrs/%s has no title: add a title to its frontmatter" % name)
        kebab = _kebab(title)
        if not kebab:
            raise GuardError("decision draft adrs/%s: the title needs letters or digits" % name)
        supers = meta.get("supersedes") or []
        if not isinstance(supers, list):
            raise GuardError("decision draft adrs/%s: supersedes must be a list" % name)
        numbers = []
        for s in supers:
            try:
                n = int(str(s))
            except ValueError:
                raise GuardError("decision draft adrs/%s: one of its supersedes values is not a decision number" % name)
            if n not in by_number:
                raise GuardError("decision draft adrs/%s supersedes %04d, which does not exist" % (name, n))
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
            old_meta, old_body = frontmatter.split(planned.get(old) or old.read_text(encoding="utf-8"),
                                                   "masterwork/canon/decisions/%04d" % n)  # never the file's name
            old_meta["status"] = "superseded by %04d" % number
            planned[old] = frontmatter.join(old_meta, old_body)
        planned[target] = frontmatter.join(adr_meta, rendered_body)
        by_number[number] = target
    return planned


def preflight(root: Path, m: package.Manifest, texts: Dict[str, bytes]) -> None:
    """What finishing would refuse for the drafts, besides `drafts.take`: a dangerous document left out without the
    human's answer, a decision draft finishing cannot render, and a document that changed since its draft began.
    Run before the final approval, so a finish refused after the yes can only come from a change made after it."""
    removals = escalation.unapproved_removals(root, m)
    if removals:
        raise GuardError("%s. First run mw package amend %s --reason '<why>', because a disagreement can be "
                         "opened only while a package is being shaped" % ("; ".join(removals), m.slug))
    _plan_adrs(root, m, texts)
    _refuse_changed(root, m, [package.dir_for(root, m.slug) / rel for rel in sorted(texts) if rel.startswith("canon/")])


def _refuse_link(root: Path, path: Path) -> None:
    link = project.symlink_on_path(root, path)
    if link is not None:
        raise project.refuse_unwritable(root, project.Unwritable("link", link))


def _archive_dest(root: Path, slug: str) -> Path:
    """Where the package folder will move: the first name under .masterwork/archive/ with nothing there, not even
    a link. Refuses a link on the package folder's path or the archive's. Makes nothing."""
    _refuse_link(root, package.dir_for(root, slug))
    base = project.paths(root).archive
    _refuse_link(root, base)
    dest, n = base / slug, 1
    while os.path.lexists(str(dest)):
        n += 1
        dest = base / ("%s-%d" % (slug, n))
    return dest


def _archive(root: Path, slug: str, final_state: str) -> Path:
    """Move the package folder to .masterwork/archive/, set the archived copy's state and remove the key for line
    hashes from it, whatever state the package was in, so the archived line hashes can no longer be checked
    against a guess at a line. The whole-file hashes have no key, and still can.

    Nothing is moved through a link, and nothing already in the archive is replaced. On any failure the package
    folder is put back where it was, its `package.md` as it was.
    """
    source, dest = package.dir_for(root, slug), _archive_dest(root, slug)
    project.ensure_local(root)
    try:
        project.make_own_dir(root, dest.parent)
    except project.Unwritable as exc:
        raise project.refuse_unwritable(root, exc)
    _refuse_link(root, dest)
    if os.path.lexists(str(dest)):  # checked, then moved: two steps, not one
        raise GuardError("%s already exists, so the package was not moved. Run the same command again."
                         % dest.relative_to(root).as_posix())
    os.rename(str(source), str(dest))
    f = dest / "package.md"
    original: Optional[bytes] = None
    try:
        original = project.read_bounded(root, f, package.MANIFEST_LIMIT)
        meta, body = frontmatter.split(original.decode("utf-8"), "package.md")
        meta["state"] = final_state
        if isinstance(meta.get("production"), dict):
            meta["production"].pop("salt", None)
        project.write_own(root, f, frontmatter.join(meta, body).encode("utf-8"))
    except BaseException as exc:
        try:
            if original is not None:
                project.write_own(root, f, original)
        finally:
            os.rename(str(dest), str(source))
        if isinstance(exc, project.Unwritable):
            raise project.refuse_unwritable(root, exc) from None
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
    if m.state not in ("approved", "in-production"):
        raise GuardError("package %s is %s, and only an approved package can be finished. mw package status %s "
                         "shows where it stands." % (slug, m.state, slug))
    state.assert_spec_frozen(root, m)
    project.refuse_symlinks(root, [package.dir_for(root, slug)])  # before the plan is read: nothing through a link
    _archive_dest(root, slug)  # and the archive it will move into, before anything is written
    # Whether the package has a plan is what approval recorded, never whether the file exists now.
    state.assert_plan_frozen(root, m)
    production.before_finish(root, m)  # a plan must have been run to its final approval, on unchanged files
    open_esc = [e.id for e in m.escalations if e.status == "open"]
    if open_esc:
        raise GuardError("%s still open, so package %s cannot be finished. mw package status %s shows %s."
                         % (package.still_open(open_esc), slug, slug, "it" if len(open_esc) == 1 else "them"))
    again = "mw package finish %s" % slug
    stray = drafts.stray_problem(root, slug)  # before any link check, which would name a file it finds
    if stray:
        raise drafts.refusal(slug, [stray], again)
    p = project.paths(root)
    pdir = package.dir_for(root, slug)
    canon_drafts = sorted((pdir / "canon").glob("*.md"))
    project.refuse_symlinks(root, [pdir / "canon", pdir / "adrs", *canon_drafts,
                                   *sorted((pdir / "adrs").glob("*.md"))])
    removals = escalation.unapproved_removals(root, m)
    if removals:
        raise GuardError("%s. First run mw package amend %s --reason '<why>', because a disagreement can be "
                         "opened only while a package is being shaped" % ("; ".join(removals), slug))
    texts = drafts.take(root, slug, again)  # each draft read once, and checked
    production.drafts_as_approved(root, m, texts)  # after a run, exactly the drafts the final approval covered
    adr_texts = _plan_adrs(root, m, texts)  # validates every draft before anything is written
    first = bool(canon_drafts or adr_texts) and not project.is_initialized(root)
    setup = [p.config, p.index, p.decisions] if first else []
    project.refuse_symlinks(root, [*setup, *(p.canon / f.name for f in canon_drafts), *sorted(adr_texts)])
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
            dest.write_text(texts["canon/%s" % f.name].decode("utf-8"), encoding="utf-8")  # the text checked
        for path, text in sorted(adr_texts.items()):
            keep(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        archive = _archive(root, slug, "finished")
    except BaseException as exc:
        failed = _put_back(root, before)
        if failed:  # the paths only: the exception's own text can hold a full path or text from a file
            raise MasterworkError("finishing failed, and these files could not be put back: %s. Look at each one "
                                  "and put it back as it was, then run mw package status %s to see where the "
                                  "package stands." % (", ".join(refs.one_line(f) for f in failed), slug)) from exc
        raise
    package.clear_current(root, slug)
    return Result(list(before), archive)


def abandon(root: Path, slug: str) -> Optional[str]:
    """Archive the package. Returns a warning to show, if any."""
    m = package.load(root, slug)
    _archive_dest(root, slug)  # no link on the package folder's path or the archive's, before anything moves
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
