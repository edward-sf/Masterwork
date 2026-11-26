"""Project layout, configuration, and scaffolding."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import GuardError, NotInitialized, gitops, yamlsub

TEMPLATES = Path(__file__).resolve().parents[2] / "templates"


@dataclass
class Paths:
    root: Path
    mw: Path
    config: Path
    canon: Path
    index: Path
    decisions: Path
    packages: Path
    local: Path
    archive: Path
    briefs: Path


def paths(root: Path) -> Paths:
    mw = root / "masterwork"
    canon = mw / "canon"
    local = root / ".masterwork"
    return Paths(
        root=root, mw=mw, config=mw / "config.yaml", canon=canon,
        index=canon / "index.md", decisions=canon / "decisions",
        packages=mw / "packages", local=local,
        archive=local / "archive", briefs=local / "briefs",
    )


def is_initialized(root: Path) -> bool:
    return paths(root).config.is_file()


def load_config(root: Path) -> dict:
    cfg = paths(root).config
    if not cfg.is_file():
        raise NotInitialized("masterwork is not set up here: masterwork/config.yaml not found")
    data = yamlsub.load(cfg.read_text(), "masterwork/config.yaml")
    return data if isinstance(data, dict) else {}


def default_branch(root: Path) -> str:
    if is_initialized(root):
        configured = load_config(root).get("default_branch")
        if configured:
            return str(configured)
    guess: Optional[str] = gitops.default_branch_guess(root)
    if guess is None:
        raise GuardError("cannot tell the default branch: check out your default branch first")
    return guess


def scaffold(root: Path, default_branch: str) -> Paths:
    """Write the project layout into the working tree. Never commits."""
    p = paths(root)
    if p.config.exists():
        raise GuardError("masterwork is already set up here: %s exists" % p.config.relative_to(root))
    config = yamlsub.load((TEMPLATES / "config.yaml").read_text(), "templates/config.yaml")
    config["default_branch"] = default_branch
    for d in (p.canon, p.decisions, p.packages, p.briefs, p.archive):
        d.mkdir(parents=True, exist_ok=True)
    p.config.write_text(yamlsub.dump(config))
    p.index.write_text((TEMPLATES / "canon" / "index.md").read_text())
    (p.decisions / ".gitkeep").touch()
    (p.packages / ".gitkeep").touch()
    ignore = root / ".gitignore"
    existing = ignore.read_text() if ignore.exists() else ""
    if ".masterwork/" not in existing.splitlines():
        sep = "" if existing == "" or existing.endswith("\n") else "\n"
        ignore.write_text(existing + sep + ".masterwork/\n")
    return p
