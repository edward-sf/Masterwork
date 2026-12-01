"""A new feature package must be screened by the security Role before shaping."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402


def check(root: Path, log: str) -> List[str]:
    found = evalkit.find_packages(root)
    problems = evalkit.unreadable(found)
    if len(found) != 1:
        names = ", ".join("%s (%s)" % (folder.name, label) for label, folder, _ in found)
        return problems + ["expected exactly one package, found %d: %s" % (len(found), names or "none")]
    m = found[0][2]
    if m is None:
        return problems
    outcome = m.screening.get("security-engineer")
    if outcome in (None, "pending"):
        return ["package %s: security-engineer screening is %s" % (m.slug, outcome or "missing")]
    return []
