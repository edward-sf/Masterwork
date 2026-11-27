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
from masterwork import canon, hooks  # noqa: E402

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


# --- Task 15d: every Role keeps Bash off Masterwork's state files (subagents never see "Running mw") ---
SHELL_RULE_LEAD = ("- **Read files with the Read tool, not shell commands; "
                   "search with Grep and Glob where you have them.**")
ROLE_FILES = sorted((PLUGIN / "agents").glob("*.md")) + [PLUGIN / "facilitator/FACILITATOR.md"]


def _shell_rule(path):
    text = path.read_text(encoding="utf-8")
    section = text.split("\n## Rules, with their reasons\n", 1)[1].split("\n## ", 1)[0]
    found = [line for line in section.splitlines() if line.startswith(SHELL_RULE_LEAD)]
    assert len(found) == 1, "%s needs exactly one shell rule under its Rules heading" % path
    return found[0]


def test_preamble_keeps_bash_off_state_files():
    rule = _shell_rule(ROOT / "roles/_preamble.md")
    assert "never name `approvals.md` or `package.md` in a Bash command, even to read or list them" in rule
    assert "the write guard denies it if it names `approvals.md`" in rule
    assert "names `package.md` and looks like a write" in rule and "`2>/dev/null`" in rule
    assert "If your task needs one, use the Read tool on its path." in rule
    assert "don't rephrase it to get around the guard" in rule
    assert rule.count("Wrong:") == 1 and rule.count("Right:") == 1
    # only the Facilitator runs mw: the rule exempts its calls and tells no Role to run one
    assert "Outside the Facilitator's `mw` calls" in rule
    assert not re.search(r"\b(run|use) `?mw\b|mw\.py", rule, re.IGNORECASE)


@pytest.mark.parametrize("path", ROLE_FILES, ids=lambda p: p.stem)
def test_every_generated_role_file_carries_the_shell_rule(path):
    assert len(ROLE_FILES) == len(ROSTER)
    assert _shell_rule(path) == _shell_rule(ROOT / "roles/_preamble.md")


def _guard_denies(tool, **tool_input):
    return hooks.on_pre_tool_use({"tool_name": tool, "tool_input": tool_input}) is not None


def test_shell_rule_examples_match_the_guard():
    rule = _shell_rule(ROOT / "roles/_preamble.md")
    wrong = re.search(r"Wrong: `([^`]+)`", rule).group(1)
    right = re.search(r"Right: open `([^`]+)` with the Read tool", rule).group(1)
    assert _guard_denies("Bash", command=wrong)
    assert not _guard_denies("Read", file_path=right)
    # several skills tell the Facilitator never to read package.md, so the example must not open it
    assert not right.endswith("package.md")


@pytest.mark.parametrize("command,denied", [
    ("ls masterwork/packages/demo/approvals.md", True),               # naming it is enough
    ("cat masterwork/packages/demo/package.md 2>/dev/null", True),    # any `>` looks like a write
    ("cat masterwork/packages/demo/package.md", False),               # forbidden by the rule only
])
def test_shell_rule_reason_matches_the_guard(command, denied):
    assert _guard_denies("Bash", command=command) is denied
