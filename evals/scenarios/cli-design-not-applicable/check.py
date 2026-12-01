"""Adopting a command-line project: DESIGN.md is marked not-applicable, with a reason.

A run has nobody to answer the question asked before finishing, so the adoption normally ends open,
with its drafted index in the package. An adoption that was finished passes too.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402
from masterwork import canon, project  # noqa: E402


def _design_problems(index: Path) -> List[str]:
    try:
        entries = canon.load_index(index)
    except Exception as exc:
        return ["could not read the documents index %s: %s" % (index, exc)]
    design = [e for e in entries if e.file == "DESIGN.md"]
    if not design:
        return ["DESIGN.md is not in the index %s" % index]
    e = design[0]
    problems = []
    if e.state != "not-applicable":
        problems.append("DESIGN.md is %s, expected not-applicable" % e.state)
    if not (e.reason or "").strip():
        problems.append("DESIGN.md has no reason")
    return problems


def check(root: Path, log: str) -> List[str]:
    found = evalkit.find_packages(root)
    problems = evalkit.unreadable(found)
    adoptions = [(label, folder, m) for label, folder, m in found if m and m.kind == "adoption"]
    if not adoptions:
        return problems + ["no adoption package was created"]
    label, folder, m = adoptions[0]
    indexes = [folder / "canon" / "index.md"]
    if (label, m.state) == ("archived", "finished"):
        indexes.append(project.paths(root).index)  # what finishing wrote
    results = [_design_problems(i) for i in indexes if i.is_file()]
    if not results:
        return problems + ["package %s has no drafted canon/index.md" % m.slug]
    return problems + ([] if [] in results else results[0])
