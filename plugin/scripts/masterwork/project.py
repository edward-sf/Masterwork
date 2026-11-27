"""Project layout, configuration, and scaffolding."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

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
    current: Path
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
        packages=local / "packages", current=local / "current", local=local,
        archive=local / "archive", briefs=local / "briefs",
    )


def ensure_local(root: Path) -> Path:
    """Make the workfile folder, which ignores itself. A .gitignore already there is never changed."""
    local = paths(root).local
    local.mkdir(parents=True, exist_ok=True)
    try:
        with (local / ".gitignore").open("x", encoding="utf-8") as f:  # exclusive: nor written through a link
            f.write("*\n")
    except FileExistsError:
        pass
    return local


def _holds_a_project(folder: Path) -> bool:
    p = paths(folder)
    if p.config.is_file():
        return True
    # ~/.masterwork is Masterwork's per-user folder, so it does not make the home folder a project.
    return p.local.is_dir() and folder.resolve() != Path.home().resolve()


def find_root(start: Path) -> Path:
    """The top of the project holding `start`.

    The git top level inside a repository; otherwise the nearest folder holding .masterwork/ or
    masterwork/config.yaml; otherwise `start` itself.
    """
    top = gitops.toplevel(start)
    if top is not None:
        return top
    start = Path(os.path.abspath(str(start)))
    return next((folder for folder in (start, *start.parents) if _holds_a_project(folder)), start)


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
