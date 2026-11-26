"""Adopting a command-line project: DESIGN.md is marked not-applicable, with a reason."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402
from masterwork import canon, package  # noqa: E402


def check(root: Path, log: str) -> List[str]:
    with evalkit.package_views(root) as views:
        adoption = None
        for v in views:
            for slug in v.slugs:
                try:
                    if package.load(v.root, slug).kind == "adoption":
                        adoption = (v, slug)
                        break
                except Exception:
                    continue
            if adoption:
                break
        if adoption is None:
            return ["no adoption package was created"]
        v, slug = adoption
        index = package.dir_for(v.root, slug) / "canon" / "index.md"
        if not index.is_file():
            return ["package %s has no drafted canon/index.md" % slug]
        try:
            entries = canon.load_index(index)
        except Exception as exc:
            return ["could not read the drafted index of %s: %s" % (slug, exc)]
    design = [e for e in entries if e.file == "DESIGN.md"]
    if not design:
        return ["DESIGN.md is not in the drafted index"]
    e = design[0]
    problems = []
    if e.state != "not-applicable":
        problems.append("DESIGN.md is %s, expected not-applicable" % e.state)
    if not (e.reason or "").strip():
        problems.append("DESIGN.md has no reason")
    return problems
