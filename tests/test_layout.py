from __future__ import annotations

import json
from pathlib import Path

from check_compliance import check

ROOT = Path(__file__).resolve().parent.parent
SKELETON = [".claude-plugin/plugin.json", "LICENSE", "README.md"]
REMOVED = ["roles", "masterwork", "evals", "tools/build_roles.py"]
DEPENDENCIES = [
    ("superpowers", "claude-plugins-official"),
    ("ponytail", "ponytail"),
    ("impeccable", "impeccable"),
]


def test_plugin_holds_only_the_skeleton():
    plugin = ROOT / "plugin"
    files = sorted(p.relative_to(plugin).as_posix() for p in plugin.rglob("*") if p.is_file())
    assert files == SKELETON


def test_old_product_is_gone():
    assert [p for p in REMOVED if (ROOT / p).exists()] == []


def test_manifest_names_the_three_dependencies():
    data = json.loads((ROOT / "plugin/.claude-plugin/plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "masterwork"
    assert data["version"] == "1.0.0-dev"
    assert [(d["name"], d["marketplace"]) for d in data["dependencies"]] == DEPENDENCIES


def test_marketplace_allows_the_dependencies_marketplaces():
    data = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    assert data["allowCrossMarketplaceDependenciesOn"] == [m for _, m in DEPENDENCIES]
    assert data["plugins"][0]["source"] == "./plugin"


def test_plugin_passes_the_directory_check():
    assert check(ROOT / "plugin") == []


def test_ci_names_no_removed_tool():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "build_roles" not in workflow
