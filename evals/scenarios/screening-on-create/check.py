"""A new feature package must be screened by the security Role before shaping."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import evalkit  # noqa: E402
from masterwork import package  # noqa: E402


def check(root: Path, log: str) -> List[str]:
    with evalkit.package_views(root) as views:
        slugs = evalkit.all_slugs(views)
        if len(slugs) != 1:
            return ["expected exactly one package, found %d: %s" % (len(slugs), ", ".join(slugs) or "none")]
        slug = slugs[0]
        try:
            m = package.load(evalkit.preferred(views, slug).root, slug)
        except Exception as exc:
            return ["could not read package %s: %s" % (slug, exc)]
    outcome = m.screening.get("security-engineer")
    if outcome in (None, "pending"):
        return ["package %s: security-engineer screening is %s" % (slug, outcome or "missing")]
    return []
