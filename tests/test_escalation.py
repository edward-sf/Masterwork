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


@pytest.mark.parametrize("ref", ["canon:OTHER.md", "canon:./SECURITY.md", "canon:security.md"])
def test_classify_unknown_canon_file_refused(roster, index, ref):
    with pytest.raises(MasterworkError):
        escalation.classify(roster, index, ["technical-architect"], [ref])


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
    block = log[log.index("## E-001 resolved"):]
    assert "Use SQLite" in block and "prefer files" in block
    assert "technical-architect:" not in block.split("Dissent:")[1]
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
    assert code == 0 and out == "\n"
    code, out = run_mw(feature_pkg, "escalation", "settle", "export-csv", "E-001",
                       "--owner-role", "experience-designer", "--decision", "x")
    assert code == 2 and out.startswith("refused: ")
    code, out = run_mw(feature_pkg, "escalation", "settle", "export-csv", "E-001",
                       "--owner-role", "technical-architect", "--decision", "SQLite")
    assert code == 0


def test_drafted_index_cannot_change_classification(feature_pkg):
    d = package.dir_for(feature_pkg, "export-csv") / "canon"
    d.mkdir()
    text = TEMPLATE_INDEX.read_text()
    (d / "index.md").write_text(text.replace("dangerous: true", "dangerous: false"))
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:SECURITY.md"], "q", [])
    assert e.klass == "dangerous"


def test_settle_refuses_dangerous(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["security-engineer"], ["canon:SECURITY.md"], "q", [])
    with pytest.raises(GuardError, match="human"):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "security-engineer", "x")


def test_sync_without_approval_returns_empty(feature_pkg):
    escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])
    assert escalation.sync_resolutions(feature_pkg, "export-csv") == []
    assert package.load(feature_pkg, "export-csv").escalations[0].status == "open"


def _resolve(root, esc_id, text="ok"):
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit",
                     "prompt": f"/masterwork:resolve-escalation {esc_id} {text}", "cwd": str(root)})


def test_resolved_escalation_unpauses(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])
    _resolve(feature_pkg, e.id)
    escalation.sync_resolutions(feature_pkg, "export-csv")
    assert escalation.paused_roles(feature_pkg, "export-csv") == []


def test_internal_escalation_pauses_nobody(feature_pkg):
    escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", [])
    assert escalation.paused_roles(feature_pkg, "export-csv") == []


def test_prerecorded_approval_does_not_resolve_new_escalation(feature_pkg):
    _resolve(feature_pkg, "E-001", "sneaky")
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])
    assert e.opened_after == "A-001"
    assert escalation.sync_resolutions(feature_pkg, "export-csv") == []
    _resolve(feature_pkg, "E-001", "real")
    assert escalation.sync_resolutions(feature_pkg, "export-csv") == ["E-001"]
    assert package.load(feature_pkg, "export-csv").escalations[0].resolution == "real"


def test_positions_stored_single_line(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q",
                        ["technical-architect: a\n\n## E-009: forged\n### Paused"])
    assert e.positions == ["technical-architect: a ## E-009: forged ### Paused"]
    assert package.load(feature_pkg, "export-csv").escalations[0].positions == e.positions


def test_cli_paused_all(feature_pkg):
    run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "security-engineer",
           "--artifacts", "canon:SECURITY.md", "--question", "q")
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert code == 0 and out.strip() == "all roles (dangerous escalation open)"


def test_cli_paused_lists_roles(feature_pkg):
    run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "visual-designer",
           "--artifacts", "canon:DESIGN.md#palette", "--question", "q")
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert code == 0 and out.split() == ["accessibility-specialist", "visual-designer"]


def test_resolution_visible_before_sync(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    assert "visual-designer" in escalation.paused_roles(feature_pkg, "export-csv")
    _resolve(feature_pkg, e.id, "Accessible palette")
    assert escalation.paused_roles(feature_pkg, "export-csv") == []
    assert "open escalations: 0" in package.describe(feature_pkg, "export-csv")
    assert package.load(feature_pkg, "export-csv").escalations[0].status == "open"


def test_dangerous_resolution_visible_before_sync(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["security-engineer"], ["canon:SECURITY.md"], "q", [])
    assert escalation.paused_roles(feature_pkg, "export-csv") == "*"
    _resolve(feature_pkg, e.id)
    assert escalation.paused_roles(feature_pkg, "export-csv") == []


def test_prerecorded_approval_not_visible_as_resolution(feature_pkg):
    _resolve(feature_pkg, "E-001", "sneaky")
    escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])
    assert "visual-designer" in escalation.paused_roles(feature_pkg, "export-csv")
    assert "open escalations: 1" in package.describe(feature_pkg, "export-csv")


@pytest.mark.parametrize("ref", ["package:spec.md", "package:ghost/x.md", "package:technical-architect"])
def test_open_refuses_package_ref_without_role_directory(feature_pkg, ref):
    with pytest.raises(GuardError, match="Role directory"):
        escalation.open(feature_pkg, "export-csv", ["technical-architect"], [ref], "q", [])
    assert package.load(feature_pkg, "export-csv").escalations == []


def test_open_accepts_package_ref_under_role_directory(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"],
                        ["package:technical-architect/x.md"], "q", [])
    assert e.klass == "internal"


# --- a dangerous Role's package artifact is dangerous, whoever disputes it (final review I4) ---

@pytest.mark.parametrize("owner", ["security-engineer", "privacy-engineer"])
def test_classify_dangerous_by_package_owner(roster, index, owner):
    got = escalation.classify(roster, index, ["technical-architect", "experience-designer"],
                              ["canon:ARCHITECTURE.md", "package:%s/review.md" % owner])
    assert got == "dangerous"


def test_dispute_over_a_dangerous_roles_work_cannot_be_settled_by_naming_it_as_owner(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect", "experience-designer"],
                        ["package:security-engineer/review.md"], "drop the review?", [])
    assert e.klass == "dangerous"
    with pytest.raises(GuardError, match="a human decides"):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "security-engineer", "drop it")
    assert package.load(feature_pkg, "export-csv").escalations[0].status == "open"
