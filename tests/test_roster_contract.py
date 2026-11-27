"""The shipped roster: the eight Workshop Roles, their ownership, and a current build."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugin"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(PLUGIN / "scripts"))

import build_roles  # noqa: E402
from masterwork import canon  # noqa: E402

ROSTER = json.loads((PLUGIN / "scripts/masterwork/roster.json").read_text())["roles"]
CANON_FILES = ["PRODUCT.md", "ARCHITECTURE.md", "SECURITY.md", "EXPERIENCE.md", "DESIGN.md",
               "ACCESSIBILITY.md", "PRIVACY.md"]


def test_eight_workshop_roles():
    assert sorted(ROSTER) == sorted(["workshop-facilitator", "product-strategist", "technical-architect",
                                     "security-engineer", "experience-designer", "visual-designer",
                                     "accessibility-specialist", "privacy-engineer"])


def test_dangerous_roles():
    assert {r for r, v in ROSTER.items() if v["dangerous"]} == {"security-engineer", "privacy-engineer"}


def test_every_canon_artifact_has_one_owner():
    owners = [a for v in ROSTER.values() for a in v["artifacts"] if a.startswith("canon:")]
    assert sorted(owners) == sorted("canon:%s" % f for f in CANON_FILES)


def test_index_owners_match_roster():
    for e in canon.load_index(PLUGIN / "templates/canon/index.md"):
        assert "canon:%s" % e.file in ROSTER[e.owner]["artifacts"]


def test_screening_roles_describe_fast_screen():
    for r in ("security-engineer", "privacy-engineer"):
        assert "Screening" in (PLUGIN / ("agents/%s.md" % r)).read_text()


def test_build_is_current():
    assert build_roles.check(ROOT / "roles", PLUGIN) == []


def test_fixture_roster_matches_generated():
    generated = (PLUGIN / "scripts/masterwork/roster.json").read_text()
    assert (ROOT / "tests/fixtures/roster.json").read_text() == generated


def test_canon_templates_exist_for_every_artifact():
    for f in CANON_FILES:
        text = (PLUGIN / "templates/canon" / f).read_text()
        assert text.startswith("# ") and "<!--" in text and "\n## " in text
    for f in ("SECURITY.md", "PRIVACY.md"):
        assert "never record unfixed vulnerabilities, secrets, or personal data here" in \
            (PLUGIN / "templates/canon" / f).read_text().lower()
