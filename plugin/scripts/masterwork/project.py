"""Project layout, configuration, and scaffolding."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from . import GuardError, NotInitialized, yamlsub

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


def index_or_template(root: Path) -> Path:
    """The project's documents index if it has one, else the plugin's template."""
    index = paths(root).index
    return index if index.is_file() else TEMPLATES / "canon" / "index.md"


def scaffold(root: Path) -> Paths:
    """Write the project layout into the working tree: what a project's first finish needs.

    An index that already exists is kept as it is.
    """
    p = paths(root)
    if p.config.exists():
        raise GuardError("masterwork is already set up here: %s exists" % p.config.relative_to(root))
    p.decisions.mkdir(parents=True, exist_ok=True)
    p.config.write_text((TEMPLATES / "config.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    if not p.index.exists():
        p.index.write_text((TEMPLATES / "canon" / "index.md").read_text(encoding="utf-8"), encoding="utf-8")
    return p
