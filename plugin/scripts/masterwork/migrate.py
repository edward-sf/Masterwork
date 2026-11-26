"""Schema versioning: report files written by a newer Masterwork."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Dict, List

from . import frontmatter, project, yamlsub

SCHEMA_VERSION = 1
MIGRATIONS: Dict[int, Callable[[Path], None]] = {}


def _files(root: Path) -> List[Path]:
    p = project.paths(root)
    found = [p.config, p.index]
    if p.packages.is_dir():
        found += sorted(p.packages.glob("*/package.md"))
    return [f for f in found if f.is_file()]


def check(root: Path) -> List[str]:
    problems: List[str] = []
    for f in _files(root):
        rel = str(f.relative_to(root))
        text = f.read_text()
        meta = yamlsub.load(text, rel) if f.suffix == ".yaml" else frontmatter.split(text, rel)[0]
        version = meta.get("schema_version") if isinstance(meta, dict) else None
        if not isinstance(version, int) or isinstance(version, bool):
            problems.append("%s: schema_version is missing" % rel)
        elif version > SCHEMA_VERSION:
            problems.append("%s: schema_version %d is newer than this Masterwork supports (%d); update the plugin"
                            % (rel, version, SCHEMA_VERSION))
    return problems
