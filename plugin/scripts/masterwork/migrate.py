"""Schema versioning: report files written by a newer Masterwork, and packages written by an older one."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List, Tuple

from . import frontmatter, project, yamlsub

SCHEMA_VERSIONS = {"config": 1, "index": 1, "package": 2}  # the newest each kind of file can be
MIGRATIONS: Dict[int, Callable[[Path], None]] = {}


def _files(root: Path) -> List[Tuple[str, Path]]:
    p = project.paths(root)
    found = [("config", p.config), ("index", p.index)]
    if p.packages.is_dir():
        found += [("package", f) for f in sorted(p.packages.glob("*/package.md"))]
    return [(kind, f) for kind, f in found if f.is_file()]


def check(root: Path) -> List[str]:
    problems: List[str] = []
    for kind, f in _files(root):
        rel = str(f.relative_to(root))
        text = f.read_text()
        meta = yamlsub.load(text, rel) if f.suffix == ".yaml" else frontmatter.split(text, rel)[0]
        version = meta.get("schema_version") if isinstance(meta, dict) else None
        newest = SCHEMA_VERSIONS[kind]
        if not isinstance(version, int) or isinstance(version, bool):
            problems.append("%s: schema_version is missing" % rel)
        elif version > newest:
            problems.append("%s: schema_version %d is newer than this Masterwork supports (%d); update the plugin"
                            % (rel, version, newest))
        elif kind == "package" and version < newest:  # no migration: the older layout had branches
            problems.append("%s: written by an older Masterwork; start a new package" % rel)
    return problems
