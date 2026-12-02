"""Overlapping canonical amendments across the open packages.

An adoption drafts every project document without declaring amendments, so it counts as touching every one of
them, whichever side of the comparison it is on. A feature package touches what it declared, and also each
project document it has drafted or recorded a starting point for, declared or not. What a package touches is shown
only as a project document's name from the plugin's own list and a section name of plain characters, never as text
from a draft's file name or a hand-edited record.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Tuple

from . import MasterworkError, package, project, refs

_PLAIN_SECTION = re.compile(r"^[a-z0-9-]+$")


def _drafted(root: Path, slug: str, documents: List[str]) -> List[str]:
    """The project documents the package has a draft of: for each name on the plugin's list, whether
    `canon/<name>` is there, a link or a FIFO included. Nothing is opened and the folder is never listed, so no
    other file name is ever seen; nothing is looked at through a link on the folder's own path."""
    folder = package.dir_for(root, slug) / "canon"
    if project.symlink_on_path(root, folder) is not None:
        return []
    return [name for name in documents if os.path.lexists(str(folder / name))]


def _touches(root: Path, m: package.Manifest) -> List[refs.Ref]:
    """The project documents a package touches: every one for an adoption; else its declared amendments, and, as
    the whole file, each document it has drafted, and each it recorded a starting point for without declaring an
    amendment of it (declaring one records its starting point too, and keeps the section it named)."""
    documents = package.document_names()
    if m.kind == "adoption":
        return [refs.Ref("canon", name) for name in documents]
    declared = set()
    for text in m.amends:
        try:
            ref = refs.parse(text)
        except ValueError:
            continue
        if ref.kind != "canon" or ref.path not in documents:
            continue
        if ref.section is not None and not _PLAIN_SECTION.match(ref.section):
            ref = refs.Ref("canon", ref.path)  # compared and shown as the whole file: no overlap is dropped
        declared.add(ref)
    named = {ref.path for ref in declared}
    whole = set(_drafted(root, m.slug, documents)) | {name for name in m.baselines
                                                       if name in documents and name not in named}
    out = {ref for ref in declared if ref.path not in whole} | {refs.Ref("canon", name) for name in whole}
    return sorted(out, key=str)


def find(root: Path, slug: str) -> List[Tuple[str, str, str]]:
    """(other package, our reference, theirs) for each overlap; unreadable packages are skipped."""
    ours = _touches(root, package.load(root, slug))
    result = set()
    for folder in project.paths(root).packages.iterdir():
        if folder.name == slug or not folder.is_dir():
            continue
        try:
            theirs = package.load(root, folder.name)
        except (MasterworkError, OSError, UnicodeError):
            continue
        for a in ours:
            for b in _touches(root, theirs):
                if refs.overlap(a, b):
                    result.add((folder.name, str(a), str(b)))
    return sorted(result)
