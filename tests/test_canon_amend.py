from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, canon, canonedit, escalation, gitops, hooks, package, screening

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def adoption_pkg(initialized):
    code, out = run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    return initialized


def state_of(root, file):
    return canon.entry(escalation.effective_index(root, "adopt"), file).state


def resolve(root, esc_id, text="ok"):
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit",
                     "prompt": "/masterwork:resolve-escalation %s %s" % (esc_id, text), "cwd": str(root)})


def test_design_not_applicable_with_reason(adoption_pkg):
    canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "not-applicable", reason="CLI, no graphical UI")
    assert state_of(adoption_pkg, "DESIGN.md") == "not-applicable"
    assert gitops.is_clean(adoption_pkg)
    assert gitops.current_branch(adoption_pkg) == "masterwork/adopt"


def test_not_applicable_needs_reason(adoption_pkg):
    with pytest.raises(GuardError, match="reason"):
        canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "not-applicable")


def test_invalid_state_and_file_refused(adoption_pkg):
    with pytest.raises(GuardError):
        canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "maybe")
    with pytest.raises(GuardError):
        canonedit.set_state(adoption_pkg, "adopt", "NOPE.md", "present")


def test_present_clears_reason(adoption_pkg):
    canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "not-applicable", reason="no UI")
    canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "present")
    assert canon.entry(escalation.effective_index(adoption_pkg, "adopt"), "DESIGN.md").reason is None


def test_no_drafted_index_refused(feature_pkg):
    with pytest.raises(GuardError, match="drafted"):
        canonedit.set_state(feature_pkg, "export-csv", "DESIGN.md", "present")


def test_refused_off_package_branch(adoption_pkg):
    gitops.checkout(adoption_pkg, "main")
    with pytest.raises(GuardError):
        canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "present")


def test_dangerous_not_applicable_requires_human(adoption_pkg):
    with pytest.raises(GuardError, match="human"):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="no personal data")
    e = escalation.open(adoption_pkg, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"],
                        "Does it handle personal data?", [])
    with pytest.raises(GuardError):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="r", escalation_id=e.id)
    resolve(adoption_pkg, e.id, "No personal data")
    escalation.sync_resolutions(adoption_pkg, "adopt")
    canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="no personal data",
                        escalation_id=e.id)
    assert package.load(adoption_pkg, "adopt").screening["privacy-engineer"] == "n/a"
    assert state_of(adoption_pkg, "PRIVACY.md") == "not-applicable"


def test_dangerous_flag_not_taken_from_drafted_index(adoption_pkg):
    drafted = package.dir_for(adoption_pkg, "adopt") / "canon" / "index.md"
    entries = canon.load_index(drafted)
    canon.entry(entries, "PRIVACY.md").dangerous = False
    canon.save_index(drafted, entries)
    gitops.commit_paths(adoption_pkg, [drafted], "test: tamper")
    with pytest.raises(GuardError, match="human"):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="no personal data")


def test_escalation_for_other_artifact_not_enough(adoption_pkg):
    e = escalation.open(adoption_pkg, "adopt", ["security-engineer"], ["canon:SECURITY.md"], "q?", [])
    resolve(adoption_pkg, e.id)
    with pytest.raises(GuardError, match="human"):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="r", escalation_id=e.id)


def _privacy_na(root):
    e = escalation.open(root, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "personal data?", [])
    resolve(root, e.id, "none")
    canonedit.set_state(root, "adopt", "PRIVACY.md", "not-applicable", reason="none", escalation_id=e.id)


@pytest.mark.parametrize("back", ["present", "undecided"])
def test_privacy_leaving_na_resets_screening(adoption_pkg, back):
    _privacy_na(adoption_pkg)
    assert package.load(adoption_pkg, "adopt").screening["privacy-engineer"] == "n/a"
    canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", back)
    assert package.load(adoption_pkg, "adopt").screening["privacy-engineer"] == "pending"
    assert state_of(adoption_pkg, "PRIVACY.md") == back


def test_privacy_na_refused_while_flagged(adoption_pkg):
    screening.record(adoption_pkg, "adopt", "privacy-engineer", "flagged", "stores emails")
    e = escalation.open(adoption_pkg, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "personal data?", [])
    resolve(adoption_pkg, e.id, "none")
    with pytest.raises(GuardError, match="flagged"):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="r", escalation_id=e.id)
    assert state_of(adoption_pkg, "PRIVACY.md") != "not-applicable"
    assert package.load(adoption_pkg, "adopt").screening["privacy-engineer"] == "flagged"


def test_declare_amendment_dedupes(feature_pkg):
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:EXPERIENCE.md#export")
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:EXPERIENCE.md#export")
    assert package.load(feature_pkg, "export-csv").amends == ["canon:EXPERIENCE.md#export"]
    with pytest.raises(GuardError):
        canonedit.declare_amendment(feature_pkg, "export-csv", "package:spec.md")
    with pytest.raises(GuardError):
        canonedit.declare_amendment(feature_pkg, "export-csv", "canon:UNKNOWN.md")
    with pytest.raises(GuardError):
        canonedit.declare_amendment(feature_pkg, "export-csv", "nonsense")


def test_cli_canon(adoption_pkg):
    code, out = run_mw(adoption_pkg, "canon", "amend", "adopt", "canon:EXPERIENCE.md#x")
    assert code == 0, out
    code, out = run_mw(adoption_pkg, "canon", "set-state", "adopt", "DESIGN.md", "not-applicable")
    assert code == 2 and "reason" in out
    code, out = run_mw(adoption_pkg, "canon", "set-state", "adopt", "DESIGN.md", "not-applicable", "--reason", "CLI")
    assert code == 0, out
