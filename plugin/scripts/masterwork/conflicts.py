"""Overlapping canonical amendments across open package branches."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import GitError, MasterworkError, gitops, package, refs


def _manifest(root: Path, ref: str, slug: str) -> Optional[package.Manifest]:
    try:
        text = gitops.run(root, "show", "%s:masterwork/packages/%s/package.md" % (ref, slug))
        return package._parse(text, slug)
    except (GitError, MasterworkError):
        return None


def _amends(m: package.Manifest) -> List[refs.Ref]:
    out = []
    for text in m.amends:
        try:
            out.append(refs.parse(text))
        except ValueError:
            pass
    return out


def _branches(root: Path) -> Dict[str, str]:
    """slug -> ref, preferring the local branch over its remote-tracking twin."""
    found = {}
    for pattern, prefix in (("refs/remotes/origin/" + package.BRANCH_PREFIX, "origin/"),
                            ("refs/heads/" + package.BRANCH_PREFIX, "")):
        out = gitops.run(root, "for-each-ref", "--format=%(refname:short)", pattern)
        head = prefix + package.BRANCH_PREFIX
        for name in out.split():
            if name.startswith(head):
                found[name[len(head):]] = name
    return found


def find(root: Path, slug: str) -> List[Tuple[str, str, str]]:
    package._check_slug(slug)
    branches = _branches(root)
    mine = _manifest(root, branches[slug], slug) if slug in branches else None
    if mine is None:
        mine = package.load(root, slug)
    ours = _amends(mine)
    result = []
    for other, ref in branches.items():
        if other == slug:
            continue
        theirs = _manifest(root, ref, other)
        if theirs is None:
            continue
        for a in ours:
            for b in _amends(theirs):
                if refs.overlap(a, b):
                    result.append((other, str(a), str(b)))
    return sorted(result)
