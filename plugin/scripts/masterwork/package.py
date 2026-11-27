"""Work packages: manifest, creation, status, and resume."""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set

from . import GitError, GuardError, MasterworkError, briefs, frontmatter, gitops, project

KINDS = ("adoption", "feature", "greenfield", "bugfix")
SLUG_RE = r"^[a-z0-9][a-z0-9-]{0,48}$"
BRANCH_PREFIX = "masterwork/"
DELIVERY_PREFIX = "masterwork: prepare delivery of"
TEMPLATES = project.TEMPLATES / "package"
SCREENERS = ("security-engineer", "privacy-engineer")
KEY_ORDER = ("schema_version", "slug", "title", "kind", "state", "base", "owner", "brief", "amends",
             "screening", "escalations", "approved_spec_sha256", "amended_after", "tracker")


@dataclass
class Escalation:
    id: str
    klass: str
    roles: List[str]
    artifacts: List[str]
    question: str
    status: str = "open"
    resolution: Optional[str] = None
    positions: List[str] = field(default_factory=list)
    opened_after: Optional[str] = None


@dataclass
class Manifest:
    schema_version: int
    slug: str
    title: str
    kind: str
    state: str
    base: str
    owner: Optional[str] = None
    brief: Optional[str] = None
    amends: List[str] = field(default_factory=list)
    screening: dict = field(default_factory=dict)
    escalations: List[Escalation] = field(default_factory=list)
    approved_spec_sha256: Optional[str] = None
    amended_after: Optional[str] = None
    tracker: dict = field(default_factory=dict)
    body: str = ""


def dir_for(root: Path, slug: str) -> Path:
    return project.paths(root).packages / slug


def _check_slug(slug: str) -> None:
    # `$` also matches before a trailing newline, so rule that out explicitly.
    if not re.match(SLUG_RE, slug) or "\n" in slug:
        raise GuardError("unsafe package name %r: use lowercase letters, digits and hyphens, "
                         "matching %s" % (slug, SLUG_RE))


def _parse(text: str, slug: str) -> Manifest:
    meta, body = frontmatter.split(text, "package.md")
    esc = []
    for e in meta.get("escalations") or []:
        if not isinstance(e, dict):
            raise MasterworkError("package.md: escalations must be mappings (package %s)" % slug)
        esc.append(Escalation(
            id=e.get("id"), klass=e.get("class"), roles=list(e.get("roles") or []),
            artifacts=list(e.get("artifacts") or []), question=e.get("question"),
            status=e.get("status", "open"), resolution=e.get("resolution"),
            positions=[str(x) for x in e.get("positions") or []], opened_after=e.get("opened_after")))
    for key in ("slug", "title", "kind", "state", "base"):
        if not isinstance(meta.get(key), str):
            raise MasterworkError("package.md: missing or invalid '%s' (package %s)" % (key, slug))
    return Manifest(
        schema_version=meta.get("schema_version", 1), slug=meta["slug"], title=meta["title"],
        kind=meta["kind"], state=meta["state"], base=meta["base"], owner=meta.get("owner"),
        brief=meta.get("brief"), amends=list(meta.get("amends") or []),
        screening=dict(meta.get("screening") or {}), escalations=esc,
        approved_spec_sha256=meta.get("approved_spec_sha256"), amended_after=meta.get("amended_after"),
        tracker=dict(meta.get("tracker") or {}), body=body)


def load(root: Path, slug: str) -> Manifest:
    f = dir_for(root, slug) / "package.md"
    if not f.is_file():
        raise MasterworkError("no package named %s on this branch (expected %s)"
                              % (slug, f.relative_to(root)))
    return _parse(f.read_text(encoding="utf-8"), slug)


def save(root: Path, m: Manifest) -> None:
    values = {
        "schema_version": m.schema_version, "slug": m.slug, "title": m.title, "kind": m.kind,
        "state": m.state, "base": m.base, "owner": m.owner, "brief": m.brief, "amends": list(m.amends),
        "screening": dict(m.screening),
        "escalations": [{"id": e.id, "class": e.klass, "roles": list(e.roles),
                         "artifacts": list(e.artifacts), "question": e.question,
                         "positions": list(e.positions), "status": e.status,
                         "resolution": e.resolution, "opened_after": e.opened_after}
                        for e in m.escalations],
        "approved_spec_sha256": m.approved_spec_sha256,
        "amended_after": m.amended_after, "tracker": dict(m.tracker)}
    meta = {k: values[k] for k in KEY_ORDER}
    f = dir_for(root, m.slug) / "package.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(frontmatter.join(meta, m.body), encoding="utf-8")


def require_shaping(m: Manifest) -> None:
    """Shaping changes (screening, artifact states, amendments, escalations) need draft or shaping."""
    if m.state not in ("draft", "shaping"):
        raise GuardError("package %s is %s, so shaping changes are closed; raise an amendment with "
                         "/masterwork:amend-package %s" % (m.slug, m.state, m.slug))


def human_resolutions(root: Path, m: Manifest) -> Dict[str, str]:
    """Open escalations that a valid human `escalation:<id>` approval has settled, as {id: decision}.

    Valid means the approval comes after the escalation was opened (`opened_after`). This is the only
    place that rule lives; callers decide whether to apply it in memory or to save it.
    """
    from . import approvals  # approvals imports this module
    records = approvals.read(root, m.slug)
    found = {}
    for esc in m.escalations:
        if esc.status != "open":
            continue
        floor = int(esc.opened_after[2:]) if esc.opened_after else 0
        rec = approvals.latest([r for r in records if int(r.id[2:]) > floor], "escalation:%s" % esc.id)
        if rec is not None:
            found[esc.id] = rec.decision
    return found


def with_resolutions(root: Path, m: Manifest) -> Manifest:
    """Apply human resolutions to `m` in memory only: nothing is saved or committed."""
    found = human_resolutions(root, m)
    for esc in m.escalations:
        if esc.id in found:
            esc.status, esc.resolution = "resolved", found[esc.id]
    return m


def spec_sha256(root: Path, slug: str) -> str:
    spec = dir_for(root, slug) / "spec.md"
    if not spec.is_file():
        raise MasterworkError("package %s has no spec.md" % slug)
    return hashlib.sha256(spec.read_bytes()).hexdigest()


PUBLISHED_DIRS = ("adrs", "canon")  # the package folders whose drafts delivery publishes


def has_drafts(root: Path, slug: str) -> bool:
    """Whether the package's canon/ or adrs/ holds anything at all: a file, folder, link or hidden file.

    A missing or empty folder holds nothing. Symbolic links are never followed, so a link or a file
    standing in for either folder counts too.
    """
    for name in PUBLISHED_DIRS:
        path = dir_for(root, slug) / name
        try:
            if path.is_symlink():
                return True
            if path.is_dir():
                if next(path.iterdir(), None) is not None:
                    return True
            elif path.exists():
                return True
        except OSError as exc:
            raise MasterworkError("cannot read %s: %s" % (path.relative_to(root), exc))
    return False


def delivery_sha256(root: Path, slug: str) -> str:
    """SHA-256 over the relative paths and bytes of the package's canon/ and adrs/, in path order.

    A missing folder counts as empty. Symbolic links are never followed: a link contributes its
    target path. Each field is length-prefixed, so different trees cannot produce the same input.
    """
    pdir = dir_for(root, slug)
    entries = []
    pending = [pdir / name for name in PUBLISHED_DIRS]
    while pending:
        path = pending.pop()
        try:
            if path.is_symlink():
                kind, data = b"link", os.fsencode(os.readlink(str(path)))
            elif path.is_dir():
                pending.extend(path.iterdir())
                continue
            elif path.is_file():
                kind, data = b"file", path.read_bytes()
            elif path.exists():
                kind, data = b"other", b""
            else:
                continue
        except OSError as exc:
            raise MasterworkError("cannot read %s: %s" % (path.relative_to(root), exc))
        entries.append((os.fsencode(path.relative_to(pdir).as_posix()), kind, data))
    digest = hashlib.sha256()
    for entry in sorted(entries):
        for part in entry:
            digest.update(b"%d:" % len(part))
            digest.update(part)
    return digest.hexdigest()


def _privacy_state(root: Path, base: str) -> Optional[str]:
    """PRIVACY.md's state in the base branch's index, read from the git tree."""
    try:
        text = gitops.run(root, "show", "%s:masterwork/canon/index.md" % base)
        meta, _ = frontmatter.split(text, "masterwork/canon/index.md")
    except (GitError, MasterworkError):
        return None
    for item in meta.get("artifacts") or []:
        if isinstance(item, dict) and item.get("file") == "PRIVACY.md":
            return item.get("state")
    return None


def _on_base(root: Path, base: str, path: str) -> bool:
    try:
        gitops.run(root, "cat-file", "-e", "%s:%s" % (base, path))
        return True
    except GitError:
        return False


def create(root: Path, slug: str, title: str, kind: str, owner: Optional[str] = None,
           brief: Optional[str] = None, base: Optional[str] = None) -> Manifest:
    _check_slug(slug)
    if kind not in KINDS:
        raise GuardError("unknown package kind %r: choose one of %s" % (kind, ", ".join(KINDS)))
    if not gitops.is_clean(root):
        raise GuardError("the working tree has uncommitted changes: commit or stash them first")
    branch = BRANCH_PREFIX + slug
    if gitops.branch_exists(root, branch):
        raise GuardError("a package named %s already exists (branch %s)" % (slug, branch))
    default = project.default_branch(root)
    base = base or default
    if not gitops.branch_exists(root, base):
        raise GuardError("base branch %s does not exist" % base)
    if brief is not None:
        b = briefs.get(root, brief)  # refuse an unknown brief before any side effect
        if b.status != "proposed":
            where = " into package %s" % b.package if b.status == "taken" and b.package else ""
            raise GuardError("brief %s is %s%s: only a proposed brief can be taken"
                             % (brief, b.status, where))
    has_setup = _on_base(root, base, "masterwork/config.yaml")
    privacy = _privacy_state(root, base)

    original = gitops.current_branch(root)
    base_sha = gitops.rev(root, base)
    gitops.checkout(root, branch, create_from=base)  # nothing is ever committed to the base
    preexisting: Optional[Set[str]] = None
    try:
        # Files the old branch ignored may show as untracked here; they are the user's, not create's.
        preexisting = _untracked(root)
        if not has_setup:
            project.scaffold(root, default)
        pdir = dir_for(root, slug)
        pdir.mkdir(parents=True, exist_ok=True)
        _, body = frontmatter.split((TEMPLATES / "package.md").read_text(encoding="utf-8"),
                                    "templates/package/package.md")
        for name in ("spec.md", "decision-log.md"):
            (pdir / name).write_text((TEMPLATES / name).read_text(encoding="utf-8"), encoding="utf-8")
        if kind in ("adoption", "greenfield"):
            (pdir / "canon").mkdir(exist_ok=True)
            index = project.paths(root).index
            (pdir / "canon" / "index.md").write_text(index.read_text(encoding="utf-8"), encoding="utf-8")
        screening = {r: "pending" for r in SCREENERS}
        if privacy == "not-applicable":
            screening["privacy-engineer"] = "n/a"
        m = Manifest(schema_version=1, slug=slug, title=title, kind=kind, state="draft", base=base,
                     owner=owner, brief=brief, screening=screening, body=body)
        save(root, m)
        to_commit = [pdir] if has_setup else [root / "masterwork", root / ".gitignore"]
        gitops.commit_paths(root, to_commit, "masterwork: create package %s" % slug)
        if brief is not None:
            briefs.set_status(root, brief, "taken", package=slug)
        return m
    except BaseException:
        _undo_create(root, original, branch, base_sha, preexisting)
        raise


def _untracked(root: Path) -> Set[str]:
    return set(gitops.run(root, "ls-files", "--others", "--exclude-standard").splitlines())


def _attempt(step: Callable[..., object], *args: object) -> None:
    try:
        step(*args)
    except Exception:
        pass  # best-effort: the original error is what the user needs to see


def _undo_create(root: Path, original: Optional[str], branch: str, base_sha: str,
                 preexisting: Optional[Set[str]]) -> None:
    """Best-effort return to the pre-create state after a failure past the checkout.

    Each step is tried on its own: one that cannot run (`checkout -- .` matches nothing when the only
    commit is empty) must not stop the rest. Only untracked files that appeared during create are
    deleted, and never anything under .masterwork/, which holds the user's local records.
    """
    _attempt(gitops.run, root, "reset", "-q")
    _attempt(gitops.run, root, "checkout", "--", ".", ":(exclude).masterwork")
    if preexisting is not None:  # without the earlier listing nothing can safely be deleted
        _attempt(_remove_new_files, root, preexisting)
    for d in (project.paths(root).packages, project.paths(root).canon, project.paths(root).mw):
        _attempt(_rmdirs, d)
    if original:
        _attempt(gitops.checkout, root, original)
    _attempt(_delete_unmoved_branch, root, branch, base_sha)


def _remove_new_files(root: Path, preexisting: Set[str]) -> None:
    for rel in _untracked(root) - preexisting:
        if rel.split("/", 1)[0].lower() != ".masterwork":
            _attempt((root / rel).unlink)


def _delete_unmoved_branch(root: Path, branch: str, base_sha: str) -> None:
    if gitops.rev(root, branch) == base_sha:
        gitops.run(root, "branch", "-D", branch)


def _rmdirs(top: Path) -> None:
    """Remove empty directories under and including top (git does not track them)."""
    if not top.is_dir():
        return
    for d in sorted((p for p in top.rglob("*") if p.is_dir()), reverse=True):
        try:
            d.rmdir()
        except OSError:
            pass
    try:
        top.rmdir()
    except OSError:
        pass


def resume(root: Path, slug: str) -> Manifest:
    _check_slug(slug)
    branch = BRANCH_PREFIX + slug
    if not gitops.branch_exists(root, branch):
        raise GuardError("no package named %s: branch %s does not exist" % (slug, branch))
    if gitops.current_branch(root) != branch:
        if not gitops.is_clean(root):
            raise GuardError("the working tree has uncommitted changes: commit or stash them first")
        gitops.checkout(root, branch)
    return load(root, slug)


def _approvals_count(root: Path, slug: str) -> int:
    f = dir_for(root, slug) / "approvals.md"
    if not f.is_file():
        return 0
    return len(re.findall(r"^## ", f.read_text(encoding="utf-8"), re.M))


def _list_line(slug: str, state: str, kind: str, title: str) -> str:
    return "%s  %s  %s  %s" % (slug, state, kind, title)


def _describe_branch(root: Path, branch: str) -> str:
    slug = branch[len(BRANCH_PREFIX):]
    try:
        text = gitops.run(root, "show", "%s:masterwork/packages/%s/package.md" % (branch, slug))
    except GitError:
        subject = gitops.run(root, "log", "-1", "--format=%s", branch).strip()
        if subject.startswith(DELIVERY_PREFIX):
            return _list_line(slug, "awaiting merge", "-", "-")
        return _list_line(slug, "no-package", "-", "-")
    try:
        m = _parse(text, slug)
    except MasterworkError:
        return _list_line(slug, "unreadable", "-", "-")
    return _list_line(slug, m.state, m.kind, m.title)


def describe(root: Path, slug: Optional[str]) -> str:
    if slug is None:
        out = gitops.run(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/" + BRANCH_PREFIX)
        branches = sorted(b for b in out.split() if b.startswith(BRANCH_PREFIX))
        if not branches:
            return "no packages"
        return "\n".join(_describe_branch(root, b) for b in branches)
    m = with_resolutions(root, load(root, slug))
    open_esc = [e for e in m.escalations if e.status == "open"]
    lines = [
        "%s: %s" % (m.slug, m.title),
        "state: %s" % m.state,
        "kind: %s" % m.kind,
        "base: %s" % m.base,
        "screening: %s" % (", ".join("%s=%s" % kv for kv in m.screening.items()) or "none"),
        "open escalations: %d" % len(open_esc),
    ]
    lines.extend("  %s [%s] %s" % (e.id, e.klass, e.question) for e in open_esc)
    lines.append("amends: %s" % (", ".join(m.amends) or "none"))
    lines.append("approvals: %d" % _approvals_count(root, slug))
    return "\n".join(lines)
