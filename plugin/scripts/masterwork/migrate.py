"""Schema versioning: report files written by a newer Masterwork, and packages written by an older one."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Tuple

from . import frontmatter, package, project, yamlsub

SCHEMA_VERSIONS = {"config": 1, "index": 1, "package": 3, "plan": 1}  # the newest each kind of file can be
MIGRATIONS: Dict[int, Callable[[Path], None]] = {}


def _files(root: Path) -> List[Tuple[str, Path]]:
    p = project.paths(root)
    found = [("config", p.config), ("index", p.index)]
    if p.packages.is_dir():
        found += [("package", f) for f in sorted(p.packages.glob("*/package.md"))]
    return [(kind, f) for kind, f in found if f.is_file()]


def _plans(root: Path) -> List[Tuple[Path, str]]:
    """Each production plan that is a real, regular file, with its text. A link or anything else is skipped
    without being opened: this runs at session start."""
    packages, found = project.paths(root).packages, []
    if packages.is_dir():
        for f in sorted(packages.glob("*/production-plan.md")):
            try:
                found.append((f, project.read_bounded(root, f).decode("utf-8")))
            except project.Unreadable:
                pass
    return found


def _version_problem(rel: str, kind: str, version: object) -> List[str]:
    newest = SCHEMA_VERSIONS[kind]
    if not isinstance(version, int) or isinstance(version, bool):
        return ["%s: schema_version is missing" % rel]
    if version > newest:
        return ["%s: schema_version %d is newer than this Masterwork supports (%d); update the plugin"
                % (rel, version, newest)]
    if kind == "package" and version < package.UPGRADED_FROM:  # no migration: the older layout had branches
        return ["%s: written by an older Masterwork; start a new package" % rel]
    return []


def check(root: Path) -> List[str]:
    problems: List[str] = []
    for kind, f in _files(root):
        rel = str(f.relative_to(root))
        text = f.read_text()
        meta = yamlsub.load(text, rel) if f.suffix == ".yaml" else frontmatter.split(text, rel)[0]
        problems += _version_problem(rel, kind, meta.get("schema_version") if isinstance(meta, dict) else None)
    for f, text in _plans(root):
        rel = f.relative_to(root).as_posix()
        try:
            meta = frontmatter.split(text, rel)[0]
        except yamlsub.YamlSubsetError as exc:  # the parser's message can quote the plan, so only the line is given
            problems.append("%s: line %d could not be read" % (rel, exc.line))
            continue
        problems += _version_problem(rel, "plan", meta.get("schema_version"))
    return problems
