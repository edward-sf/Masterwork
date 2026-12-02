"""Work packages: manifest, creation, status, and resume."""
from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from . import GuardError, MasterworkError, briefs, canon, frontmatter, project

KINDS = ("feature", "adoption")
SCHEMA_VERSION = 3
UPGRADED_FROM = 2  # read as the newest version and saved as it; anything older is left as it is
SLUG_RE = r"^[a-z0-9][a-z0-9-]{0,48}$"
MANIFEST_LIMIT = 16 * 1024 * 1024  # what the schema check reads of a package.md; an ordinary one is far smaller
POINTER_LIMIT = 256  # .masterwork/current holds one package name
TEMPLATES = project.TEMPLATES / "package"
SCREENERS = ("security-engineer", "privacy-engineer")
KEY_ORDER = ("schema_version", "slug", "title", "kind", "state", "owner", "brief", "amends", "baselines",
             "screening", "escalations", "approved_spec_sha256", "tracker",
             "approved_plan_sha256", "last_step", "last_answer", "production", "plan_read")
PLAN_READ_OUTCOMES = ("clear", "flagged", "reviewed")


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


@dataclass
class Manifest:
    schema_version: int
    slug: str
    title: str
    kind: str
    state: str
    owner: Optional[str] = None
    brief: Optional[str] = None
    amends: List[str] = field(default_factory=list)
    # What each project document held when this package's draft of it was started: its hash, or None if absent.
    baselines: Dict[str, Optional[str]] = field(default_factory=dict)
    screening: dict = field(default_factory=dict)
    escalations: List[Escalation] = field(default_factory=list)
    approved_spec_sha256: Optional[str] = None
    tracker: dict = field(default_factory=dict)
    # The plan's hash at approval, or None when the package was approved with no production plan.
    approved_plan_sha256: Optional[str] = None
    last_step: int = 0  # the newest step number issued to a production stage; it never goes down
    last_answer: int = 0  # the newest answer number recorded (G-<n>); an amend keeps it, so no id repeats
    production: dict = field(default_factory=dict)  # identifiers, stage names, counters and hashes only
    # The Security Engineer's read of the production plan: its outcome and the hash of the plan that was read.
    plan_read: Optional[dict] = None
    body: str = ""


def dir_for(root: Path, slug: str) -> Path:
    return project.paths(root).packages / slug


def is_name(name: str) -> bool:
    """Whether a name is a package name: the one test of it."""
    # `$` also matches before a trailing newline, so rule that out explicitly.
    return bool(re.match(SLUG_RE, name)) and "\n" not in name


def _check_slug(slug: str) -> None:
    if not is_name(slug):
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
            positions=[str(x) for x in e.get("positions") or []]))
    for key in ("slug", "title", "kind", "state"):
        if not isinstance(meta.get(key), str):
            raise MasterworkError("package.md: missing or invalid '%s' (package %s)" % (key, slug))
    baselines = meta.get("baselines") or {}
    if not isinstance(baselines, dict) or any(v is not None and not isinstance(v, str) for v in baselines.values()):
        raise MasterworkError("package.md: baselines must map each document to its hash or null (package %s)" % slug)
    plan_hash, last_step, production = meta.get("approved_plan_sha256"), meta.get("last_step", 0), meta.get("production")
    if plan_hash is not None and not isinstance(plan_hash, str):
        raise MasterworkError("package.md: approved_plan_sha256 must be a hash or null (package %s)" % slug)
    if not isinstance(last_step, int) or isinstance(last_step, bool) or last_step < 0:
        raise MasterworkError("package.md: last_step must be a whole number (package %s)" % slug)
    if production is not None and not isinstance(production, dict):
        raise MasterworkError("package.md: production must be a mapping (package %s)" % slug)
    last_answer = meta.get("last_answer", 0)  # absent in a manifest written before the field existed
    if not isinstance(last_answer, int) or isinstance(last_answer, bool) or last_answer < 0:
        raise MasterworkError("package.md: last_answer must be a whole number (package %s)" % slug)
    read = meta.get("plan_read")  # absent in a manifest written before the field existed
    if read is not None and not _is_plan_read(read):
        raise MasterworkError("package.md: plan_read must be null, or an outcome and the plan's hash (package %s)"
                              % slug)
    return Manifest(
        approved_plan_sha256=plan_hash, last_step=last_step, last_answer=last_answer,
        production=dict(production or {}),
        plan_read=None if read is None else dict(read),
        schema_version=meta.get("schema_version", 1), slug=meta["slug"], title=meta["title"],
        kind=meta["kind"], state=meta["state"], owner=meta.get("owner"),
        brief=meta.get("brief"), amends=list(meta.get("amends") or []), baselines=dict(baselines),
        screening=dict(meta.get("screening") or {}), escalations=esc,
        approved_spec_sha256=meta.get("approved_spec_sha256"),
        tracker=dict(meta.get("tracker") or {}), body=body)


def _is_plan_read(value: object) -> bool:
    return (isinstance(value, dict) and set(value) == {"outcome", "sha256"}
            and value["outcome"] in PLAN_READ_OUTCOMES and isinstance(value["sha256"], str)
            and len(value["sha256"]) == 64 and not value["sha256"].strip("0123456789abcdef"))


def _is_open(root: Path, slug: str) -> bool:
    return is_name(slug) and (dir_for(root, slug) / "package.md").is_file()


def open_names(root: Path) -> List[str]:
    packages = project.paths(root).packages
    if not packages.is_dir():
        return []
    return sorted(d.name for d in packages.iterdir() if _is_open(root, d.name))


def _open_list(root: Path) -> str:
    names = open_names(root)
    return "Open packages: %s." % ", ".join(names) if names else "There are no open packages."


def current(root: Path) -> Optional[str]:
    """The package in progress, or None if the pointer is absent, unreadable or names no open package.

    The pointer is read only as an ordinary file inside the project, never through a link."""
    try:
        slug = project.read_bounded(root, project.paths(root).current, POINTER_LIMIT).decode("utf-8").strip()
    except project.Unreadable:
        return None
    return slug if _is_open(root, slug) else None


def set_current(root: Path, slug: str) -> None:
    project.ensure_local(root)
    project.paths(root).current.write_text(slug + "\n", encoding="utf-8")


def clear_current(root: Path, slug: str) -> None:
    """Forget the current package if it is `slug`.

    Never fails: a pointer left naming a package that is not open already means there is none.
    """
    pointer = project.paths(root).current
    try:
        if pointer.read_text(encoding="utf-8").strip() == slug:
            pointer.unlink()
    except (OSError, UnicodeError):
        pass


def _require_open(root: Path, slug: str) -> None:
    _check_slug(slug)
    if not _is_open(root, slug):
        raise GuardError("no open package named %s. %s" % (slug, _open_list(root)))


def resolve(root: Path, name: Optional[str]) -> str:
    """The open package a command is about: `name`, or the current one when no name is given."""
    if name is not None:
        _require_open(root, name)
        return name
    slug = current(root)
    if slug is None:
        names = open_names(root)
        ask = " Name one, or ask to resume one." if names else ""
        raise GuardError("no package is in progress right now. %s%s" % (_open_list(root), ask))
    return slug


def load(root: Path, slug: str) -> Manifest:
    """The open package's manifest. Every command about a package comes through here."""
    _require_open(root, slug)
    f = dir_for(root, slug) / "package.md"
    m = _parse(f.read_text(encoding="utf-8"), slug)
    version = m.schema_version
    if isinstance(version, int) and not isinstance(version, bool) and version > SCHEMA_VERSION:
        # before any change: an older Masterwork would drop what it does not know when it saves
        raise MasterworkError("%s: schema_version %d is newer than this Masterwork supports (%d); update the plugin"
                              % (f.relative_to(root).as_posix(), version, SCHEMA_VERSION))
    return m


def save(root: Path, m: Manifest) -> None:
    if m.schema_version == UPGRADED_FROM:
        m.schema_version = SCHEMA_VERSION
    values = {
        "approved_plan_sha256": m.approved_plan_sha256, "last_step": m.last_step, "last_answer": m.last_answer,
        "production": m.production,
        "plan_read": None if m.plan_read is None else dict(m.plan_read),
        "schema_version": m.schema_version, "slug": m.slug, "title": m.title, "kind": m.kind,
        "state": m.state, "owner": m.owner, "brief": m.brief, "amends": list(m.amends),
        "baselines": dict(m.baselines), "screening": dict(m.screening),
        "escalations": [{"id": e.id, "class": e.klass, "roles": list(e.roles),
                         "artifacts": list(e.artifacts), "question": e.question,
                         "positions": list(e.positions), "status": e.status,
                         "resolution": e.resolution}
                        for e in m.escalations],
        "approved_spec_sha256": m.approved_spec_sha256, "tracker": dict(m.tracker)}
    meta = {k: values[k] for k in KEY_ORDER}
    f = dir_for(root, m.slug) / "package.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(frontmatter.join(meta, m.body), encoding="utf-8")


def require_shaping(m: Manifest) -> None:
    """Shaping changes (screening, artifact states, amendments, escalations) need draft or shaping."""
    if m.state not in ("draft", "shaping"):
        raise GuardError("package %s is %s, so shaping changes are closed; amend the package with "
                         "mw package amend %s --reason '<why>'" % (m.slug, m.state, m.slug))


def spec_sha256(root: Path, slug: str) -> str:
    spec = dir_for(root, slug) / "spec.md"
    if not spec.is_file():
        raise MasterworkError("package %s has no spec.md" % slug)
    return hashlib.sha256(spec.read_bytes()).hexdigest()


def document_names() -> List[str]:
    """The project documents a package can draft: the index and each file the plugin's own index lists."""
    return ["index.md"] + [e.file for e in canon.load_index(project.TEMPLATES / "canon" / "index.md")]


def document_sha256(root: Path, file: str) -> Optional[str]:
    """The hash of the project's masterwork/canon/<file> as it is now, or None if there is no such file."""
    document = project.paths(root).canon / file
    return hashlib.sha256(document.read_bytes()).hexdigest() if document.is_file() else None


def _privacy_not_applicable(index: Path) -> bool:
    try:
        entries = canon.load_index(index)
    except MasterworkError:
        return False  # an unreadable index vouches for nothing: privacy is screened
    return any(e.file == "PRIVACY.md" and e.state == "not-applicable" for e in entries)


def create(root: Path, slug: str, title: str, kind: str, owner: Optional[str] = None,
           brief: Optional[str] = None) -> Manifest:
    _check_slug(slug)
    if kind not in KINDS:
        raise GuardError("unknown package kind %r: choose one of %s" % (kind, ", ".join(KINDS)))
    if project.paths(root).local.is_symlink():  # finishing refuses a link, so say it before any work is done
        raise GuardError(".masterwork is a symbolic link: Masterwork keeps its working files in a real folder at "
                         "the top of the project. Replace the link with a real folder, then start again")
    pdir = dir_for(root, slug)
    if pdir.exists() or pdir.is_symlink():
        raise GuardError("a package named %s already exists" % slug)
    if brief is not None:
        b = briefs.get(root, brief)  # refuse an unknown brief before any side effect
        if b.status != "proposed":
            where = " into package %s" % b.package if b.status == "taken" and b.package else ""
            raise GuardError("brief %s is %s%s: only a proposed brief can be taken"
                             % (brief, b.status, where))
    index = project.index_or_template(root)
    screening = {r: "pending" for r in SCREENERS}
    if _privacy_not_applicable(index):
        screening["privacy-engineer"] = "n/a"

    project.ensure_local(root)
    pdir.mkdir(parents=True)
    try:
        _, body = frontmatter.split((TEMPLATES / "package.md").read_text(encoding="utf-8"),
                                    "templates/package/package.md")
        for name in ("spec.md", "decision-log.md"):
            (pdir / name).write_text((TEMPLATES / name).read_text(encoding="utf-8"), encoding="utf-8")
        baselines: Dict[str, Optional[str]] = {}
        if kind == "adoption":  # an adoption drafts every document, so each starting point is now
            baselines = {name: document_sha256(root, name) for name in document_names()}
            (pdir / "canon").mkdir()
            (pdir / "canon" / "index.md").write_text(index.read_text(encoding="utf-8"), encoding="utf-8")
        m = Manifest(schema_version=SCHEMA_VERSION, slug=slug, title=title, kind=kind, state="draft",
                     owner=owner, brief=brief, baselines=baselines, screening=screening, body=body)
        save(root, m)
        if brief is not None:
            briefs.set_status(root, brief, "taken", package=slug)  # last: nothing in here can fail after it
    except BaseException:
        shutil.rmtree(str(pdir), ignore_errors=True)  # only the folder made above
        raise
    set_current(root, slug)  # outside the try: the package exists whether or not this succeeds
    return m


def resume(root: Path, slug: str) -> Manifest:
    """Make `slug` the current package."""
    m = load(root, slug)
    set_current(root, slug)
    return m


def _list_line(slug: str, state: str, kind: str, title: str) -> str:
    return "%s  %s  %s  %s" % (slug, state, kind, title)


def _describe_folder(root: Path, slug: str) -> str:
    try:
        m = load(root, slug)
    except (MasterworkError, OSError, UnicodeError):
        return _list_line(slug, "unreadable", "-", "-")
    return _list_line(slug, m.state, m.kind, m.title)


def listing(root: Path) -> str:
    """One line per open package; the current one starts with `* `."""
    now = current(root)
    lines = ["%s%s" % ("* " if n == now else "  ", _describe_folder(root, n)) for n in open_names(root)]
    return "\n".join(lines) or "no open packages"


def describe(root: Path, slug: Optional[str]) -> str:
    if slug is None:
        packages = project.paths(root).packages
        names = sorted(d.name for d in packages.iterdir() if d.is_dir()) if packages.is_dir() else []
        if not names:
            return "no packages"
        return "\n".join(_describe_folder(root, n) for n in names)
    m = load(root, slug)
    open_esc = [e for e in m.escalations if e.status == "open"]
    lines = [
        "%s: %s" % (m.slug, m.title),
        "state: %s" % m.state,
        "kind: %s" % m.kind,
        "screening: %s" % (", ".join("%s=%s" % kv for kv in m.screening.items()) or "none"),
        "open escalations: %d" % len(open_esc),
    ]
    lines.extend("  %s [%s] %s" % (e.id, e.klass, e.question) for e in open_esc)
    lines.append("amends: %s" % (", ".join(m.amends) or "none"))
    return "\n".join(lines)
