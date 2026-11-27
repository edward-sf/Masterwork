"""Overlapping canonical amendments across the open packages."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from . import MasterworkError, package, project, refs


def _amends(m: package.Manifest) -> List[refs.Ref]:
    out = []
    for text in m.amends:
        try:
            out.append(refs.parse(text))
        except ValueError:
            pass
    return out


def find(root: Path, slug: str) -> List[Tuple[str, str, str]]:
    """(other package, our reference, theirs) for each overlap; unreadable packages are skipped."""
    ours = _amends(package.load(root, slug))
    result = []
    for folder in project.paths(root).packages.iterdir():
        if folder.name == slug or not folder.is_dir():
            continue
        try:
            theirs = package.load(root, folder.name)
        except (MasterworkError, OSError, UnicodeError):
            continue
        for a in ours:
            for b in _amends(theirs):
                if refs.overlap(a, b):
                    result.append((folder.name, str(a), str(b)))
    return sorted(result)
