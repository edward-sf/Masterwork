from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, MasterworkError, canon, escalation, gitops, hooks, package

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
TEMPLATE_INDEX = Path(__file__).parent.parent / "plugin" / "templates" / "canon" / "index.md"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def roster():
    return escalation.load_roster()


@pytest.fixture
def index():
    return canon.load_index(TEMPLATE_INDEX)


def test_classify_dangerous_by_role(roster, index):
    assert escalation.classify(roster, index, ["security-engineer", "visual-designer"], ["canon:DESIGN.md#palette"]) == "dangerous"


def test_classify_dangerous_by_artifact(roster, index):
    assert escalation.classify(roster, index, ["technical-architect"], ["canon:SECURITY.md"]) == "dangerous"


def test_classify_user_facing_by_artifact(roster, index):
    assert escalation.classify(roster, index, ["technical-architect"], ["canon:DESIGN.md#palette"]) == "user-facing"


def test_classify_user_facing_by_package_owner(roster, index):
    assert escalation.classify(roster, index, ["visual-designer"], ["package:visual-designer/x.md"]) == "user-facing"


def test_classify_participant_owning_user_facing_does_not_count(roster, index):
    assert escalation.classify(roster, index, ["visual-designer", "technical-architect"],
                               ["canon:ARCHITECTURE.md#stack"]) == "internal"


def test_classify_internal(roster, index):
    assert escalation.classify(roster, index, ["technical-architect"], ["canon:ARCHITECTURE.md#stack"]) == "internal"


def test_classify_package_artifact_internal(roster, index):
    assert escalation.classify(roster, index, ["technical-architect"], ["package:technical-architect/x.md"]) == "internal"


def test_classify_unknown_canon_file_is_neutral(roster, index):
    assert escalation.classify(roster, index, ["technical-architect"], ["canon:OTHER.md"]) == "internal"


def test_classify_unknown_role_refused(roster, index):
    with pytest.raises(MasterworkError, match="ghost"):
        escalation.classify(roster, index, ["ghost"], ["canon:DESIGN.md"])


def test_classify_bad_ref_kind_refused(roster, index):
    with pytest.raises(MasterworkError):
        escalation.classify(roster, index, ["technical-architect"], ["brief:x.md"])
    with pytest.raises(MasterworkError):
        escalation.classify(roster, index, ["technical-architect"], ["nonsense"])


def test_open_assigns_id_and_class_and_logs_card(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer", "accessibility-specialist"],
                        ["canon:DESIGN.md#palette"], "Primary button colour?",
                        ["visual-designer: brand palette", "accessibility-specialist: WCAG AA"])
    assert (e.id, e.klass, e.status) == ("E-001", "user-facing", "open")
    log = (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text()
    assert "E-001" in log and "brand palette" in log and "Primary button colour?" in log
    assert gitops.is_clean(feature_pkg)
    subject = gitops.run(feature_pkg, "log", "-1", "--format=%s").strip()
    assert subject == "masterwork: export-csv open escalation E-001 (user-facing)"


def test_open_second_gets_next_id(feature_pkg):
    escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q1", [])
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q2", [])
    assert e.id == "E-002"


@pytest.mark.parametrize("roles,artifacts,question", [
    ([], ["canon:DESIGN.md"], "q"), (["visual-designer"], [], "q"), (["visual-designer"], ["canon:DESIGN.md"], "  ")])
def test_open_validates_inputs(feature_pkg, roles, artifacts, question):
    with pytest.raises(GuardError):
        escalation.open(feature_pkg, "export-csv", roles, artifacts, question, [])


def test_open_refuses_off_package_branch(feature_pkg):
    gitops.checkout(feature_pkg, "main")
    with pytest.raises(GuardError, match="branch"):
        escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])


def test_settle_internal_requires_owner(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect", "experience-designer"],
                        ["canon:ARCHITECTURE.md#stack"], "q", ["experience-designer: prefer files"])
    with pytest.raises(GuardError):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "experience-designer", "x")
    done = escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "Use SQLite")
    assert done.status == "resolved" and done.resolution == "Use SQLite"
    log = (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text()
    assert "Use SQLite" in log and "prefer files" in log
    assert gitops.is_clean(feature_pkg)
    assert gitops.run(feature_pkg, "log", "-1", "--format=%s").strip() == "masterwork: export-csv settle E-001"


def test_settle_package_ref_owner_by_segment(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"],
                        ["package:technical-architect/design.md"], "q", [])
    with pytest.raises(GuardError):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "experience-designer", "x")
    assert escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "ok").status == "resolved"


def test_settle_refuses_non_internal(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    with pytest.raises(GuardError, match="human"):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "visual-designer", "x")


def test_settle_unknown_or_resolved(feature_pkg):
    with pytest.raises(GuardError):
        escalation.settle_internal(feature_pkg, "export-csv", "E-009", "technical-architect", "x")
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", [])
    escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "x")
    with pytest.raises(GuardError):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "y")


def test_human_resolution_via_approval(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit",
                     "prompt": f"/masterwork:resolve-escalation {e.id} Accessible palette", "cwd": str(feature_pkg)})
    assert escalation.sync_resolutions(feature_pkg, "export-csv") == ["E-001"]
    assert package.load(feature_pkg, "export-csv").escalations[0].resolution == "Accessible palette"
    assert gitops.is_clean(feature_pkg)
    assert escalation.sync_resolutions(feature_pkg, "export-csv") == []


def test_paused_roles(feature_pkg):
    assert escalation.paused_roles(feature_pkg, "export-csv") == []
    escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    paused = escalation.paused_roles(feature_pkg, "export-csv")
    assert "visual-designer" in paused and "accessibility-specialist" in paused
    assert "technical-architect" not in paused
    escalation.open(feature_pkg, "export-csv", ["security-engineer"], ["canon:SECURITY.md"], "q", [])
    assert escalation.paused_roles(feature_pkg, "export-csv") == "*"


def test_effective_index_prefers_package_draft(feature_pkg):
    base = escalation.effective_index(feature_pkg, "export-csv")
    assert len(base) == 7
    d = package.dir_for(feature_pkg, "export-csv") / "canon"
    d.mkdir()
    text = TEMPLATE_INDEX.read_text().replace("file: PRODUCT.md", "file: OTHER.md")
    (d / "index.md").write_text(text)
    assert any(e.file == "OTHER.md" for e in escalation.effective_index(feature_pkg, "export-csv"))


def test_cli_open_settle_paused(feature_pkg):
    code, out = run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "technical-architect,experience-designer",
                       "--artifacts", "canon:ARCHITECTURE.md#stack", "--question", "Which store?",
                       "--position", "technical-architect: SQLite", "--position", "experience-designer: files")
    assert code == 0 and "E-001" in out and "SQLite" in out
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert code == 0
    code, out = run_mw(feature_pkg, "escalation", "settle", "export-csv", "E-001",
                       "--owner-role", "experience-designer", "--decision", "x")
    assert code == 2 and out.startswith("refused: ")
    code, out = run_mw(feature_pkg, "escalation", "settle", "export-csv", "E-001",
                       "--owner-role", "technical-architect", "--decision", "SQLite")
    assert code == 0


def test_cli_paused_all(feature_pkg):
    run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "security-engineer",
           "--artifacts", "canon:SECURITY.md", "--question", "q")
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert code == 0 and out.strip() == "all roles (dangerous escalation open)"
