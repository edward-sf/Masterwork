"""Overlapping canonical amendments across the open packages.

An adoption drafts every project document without declaring amendments, so it counts as touching every one of
them, whichever side of the comparison it is on. What a package touches is shown only as a project document's
name and a section name of plain characters, never as text from a draft's file name or a hand-edited record.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from . import MasterworkError, package, project, refs

_PLAIN_SECTION = re.compile(r"^[a-z0-9-]+$")


def _touches(m: package.Manifest) -> List[refs.Ref]:
    """The project documents a package touches: every one for an adoption, else its declared amendments."""
    documents = package.document_names()
    if m.kind == "adoption":
        return [refs.Ref("canon", name) for name in documents]
    out = []
    for text in m.amends:
        try:
            ref = refs.parse(text)
        except ValueError:
            continue
        if ref.kind != "canon" or ref.path not in documents:
            continue
        if ref.section is not None and not _PLAIN_SECTION.match(ref.section):
            ref = refs.Ref("canon", ref.path)  # compared and shown as the whole file: no overlap is dropped
        out.append(ref)
    return out


def find(root: Path, slug: str) -> List[Tuple[str, str, str]]:
    """(other package, our reference, theirs) for each overlap; unreadable packages are skipped."""
    ours = _touches(package.load(root, slug))
    result = set()
    for folder in project.paths(root).packages.iterdir():
        if folder.name == slug or not folder.is_dir():
            continue
        try:
            theirs = package.load(root, folder.name)
        except (MasterworkError, OSError, UnicodeError):
            continue
        for a in ours:
            for b in _touches(theirs):
                if refs.overlap(a, b):
                    result.add((folder.name, str(a), str(b)))
    return sorted(result)
