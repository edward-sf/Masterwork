"""Schema versioning: report files written by a newer Masterwork, and packages written by an older one.

This runs at session start, on files anyone may have written, so what it reports is fixed text only: a fixed
label, a package name that passed the name test, a schema version, a line number or a count. No parser message,
exception text or text from a file is passed on. Every file is read through `project.read_bounded`, so nothing
is read through a link, from a file that is not an ordinary file, or past a size limit, and a folder whose name
is not a package name is counted, never opened.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional

from . import frontmatter, package, project, yamlsub

SCHEMA_VERSIONS = {"config": 1, "index": 1, "package": 3, "plan": 1}  # the newest each kind of file can be
MIGRATIONS: Dict[int, Callable[[Path], None]] = {}
CONFIG_LABEL = "masterwork/config.yaml"
INDEX_LABEL = "masterwork/canon/index.md"
UNREADABLE = "%s: could not be read as an ordinary UTF-8 text file"
UNPARSED = "%s: line %d could not be read"
ODD_ONE = ("1 folder in .masterwork/packages has a name Masterwork does not use, so it was not checked; package "
           "names use lowercase letters, digits and hyphens")
ODD_MANY = ("%d folders in .masterwork/packages have names Masterwork does not use, so they were not checked; "
            "package names use lowercase letters, digits and hyphens")


class Problem(NamedTuple):
    package: Optional[str]  # the package it belongs to, a valid name, or None
    text: str


def _version_problem(rel: str, kind: str, version: object) -> List[str]:
    newest = SCHEMA_VERSIONS[kind]
    if not isinstance(version, int) or isinstance(version, bool):
        return ["%s: schema_version is missing" % rel]
    if version > newest:
        return ["%s: schema_version %d is newer than this Masterwork supports (%d); update the plugin"
                % (rel, version, newest)]
    if kind == "package" and version < package.UPGRADED_FROM:  # no migration: the older layout had branches
        return ["%s: written by an older Masterwork; start a new package" % rel]
    return []


def _one(root: Path, path: Path, label: str, kind: str, limit: int, skip_unreadable: bool = False) -> List[str]:
    """The problems of one file, in fixed text. A file that is not there has none."""
    if not os.path.lexists(str(path)):
        return []
    try:
        text = project.read_bounded(root, path, limit).decode("utf-8")
    except project.Unreadable:
        return [] if skip_unreadable else [UNREADABLE % label]
    try:
        meta = yamlsub.load(text, label) if path.suffix == ".yaml" else frontmatter.split(text, label)[0]
    except yamlsub.YamlSubsetError as exc:  # its message can quote the file, so only the line is given
        return [UNPARSED % (label, exc.line)]
    return _version_problem(label, kind, meta.get("schema_version") if isinstance(meta, dict) else None)


def found(root: Path) -> List[Problem]:
    """Every schema problem, each with the package it belongs to."""
    p = project.paths(root)
    problems = [Problem(None, t) for t in _one(root, p.config, CONFIG_LABEL, "config", project.MAX_READ)]
    problems += [Problem(None, t) for t in _one(root, p.index, INDEX_LABEL, "index", project.MAX_READ)]
    odd = 0
    if p.packages.is_dir() and not p.packages.is_symlink():
        for name in sorted(os.listdir(str(p.packages))):
            folder = p.packages / name
            if not package.is_name(name):
                if any(os.path.lexists(str(folder / f)) for f in ("package.md", "production-plan.md")):
                    odd += 1
                continue
            where = ".masterwork/packages/%s/" % name
            problems += [Problem(name, t) for t in _one(root, folder / "package.md", where + "package.md",
                                                        "package", package.MANIFEST_LIMIT)]
            problems += [Problem(name, t) for t in _one(root, folder / "production-plan.md",
                                                        where + "production-plan.md", "plan", project.MAX_READ,
                                                        skip_unreadable=True)]
    if odd:
        problems.append(Problem(None, ODD_ONE if odd == 1 else ODD_MANY % odd))
    return problems


def check(root: Path) -> List[str]:
    return [problem.text for problem in found(root)]
