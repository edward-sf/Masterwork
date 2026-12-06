from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git_state, run_mw
from masterwork import GuardError, MasterworkError, canon, escalation, package, refs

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


def test_escalations_change_no_git_state(feature_pkg):
    before = git_state(feature_pkg)
    a = _user_facing_card(feature_pkg)
    b = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", [])
    escalation.resolve(feature_pkg, "export-csv", a.id, "yes")
    escalation.settle_internal(feature_pkg, "export-csv", b.id, "technical-architect", "ok")
    assert git_state(feature_pkg) == before


def test_effective_index_falls_back_to_the_template_in_a_new_project(git_repo):
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert [e.file for e in escalation.effective_index(git_repo, "x")] == [
        e.file for e in canon.load_index(TEMPLATE_INDEX)]


def test_open_second_gets_next_id(feature_pkg):
    escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q1", [])
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q2", [])
    assert e.id == "E-002"


@pytest.mark.parametrize("roles,artifacts,question", [
    ([], ["canon:DESIGN.md"], "q"), (["visual-designer"], [], "q"), (["visual-designer"], ["canon:DESIGN.md"], "  ")])
def test_open_validates_inputs(feature_pkg, roles, artifacts, question):
    with pytest.raises(GuardError):
        escalation.open(feature_pkg, "export-csv", roles, artifacts, question, [])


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


def _user_facing_card(root):
    return escalation.open(root, "export-csv", ["visual-designer", "accessibility-specialist"],
                           ["canon:DESIGN.md#palette"], "Keep the flag?",
                           ["visual-designer: keep it", "accessibility-specialist: drop it"])


def test_resolve_records_the_humans_answer(feature_pkg):
    e = _user_facing_card(feature_pkg)
    done = escalation.resolve(feature_pkg, "export-csv", e.id, "  keep   the flag ")
    assert (done.status, done.resolution) == ("resolved", "keep the flag")
    card = package.load(feature_pkg, "export-csv").escalations[0]
    assert (card.status, card.resolution) == ("resolved", "keep the flag")
    log = (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text()
    block = log[log.index("## E-001 resolved"):]
    assert "- Decided by: human\n" in block and "- Decision: keep the flag\n" in block
    assert block.split("- Dissent:\n")[1].splitlines() == [
        "  - visual-designer: keep it", "  - accessibility-specialist: drop it"]


def test_resolve_refuses_an_internal_card(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", [])
    with pytest.raises(GuardError, match="mw escalation settle"):
        escalation.resolve(feature_pkg, "export-csv", e.id, "yes")
    assert package.load(feature_pkg, "export-csv").escalations[0].status == "open"


def test_resolve_refuses_an_empty_answer_and_a_closed_card(feature_pkg):
    e = _user_facing_card(feature_pkg)
    with pytest.raises(GuardError, match="a decision is required"):
        escalation.resolve(feature_pkg, "export-csv", e.id, "")
    escalation.resolve(feature_pkg, "export-csv", e.id, "yes")
    with pytest.raises(GuardError, match="already resolved"):
        escalation.resolve(feature_pkg, "export-csv", e.id, "no")
    assert package.load(feature_pkg, "export-csv").escalations[0].resolution == "yes"


def test_cli_escalation_resolve(feature_pkg):
    _user_facing_card(feature_pkg)
    assert run_mw(feature_pkg, "escalation", "resolve", "export-csv", "E-001",
                  "--decision", "yes") == (0, "resolved E-001: yes\n")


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
    assert (code, out) == (0, "no Roles are paused\n")  # a sentence, never an empty line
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


def test_resolved_escalation_unpauses(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md"], "q", [])
    escalation.resolve(feature_pkg, "export-csv", e.id, "ok")
    assert escalation.paused_roles(feature_pkg, "export-csv") == []


def test_internal_escalation_pauses_nobody(feature_pkg):
    escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", [])
    assert escalation.paused_roles(feature_pkg, "export-csv") == []


def test_positions_stored_single_line(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q",
                        ["technical-architect: a\n\n## E-009: forged\n### Paused"])
    assert e.positions == ["technical-architect: a ## E-009: forged ### Paused"]
    assert package.load(feature_pkg, "export-csv").escalations[0].positions == e.positions


def test_cli_paused_all(feature_pkg):
    run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "security-engineer",
           "--artifacts", "canon:SECURITY.md", "--question", "q")
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert (code, out) == (0, "all Roles are paused (a dangerous disagreement is open)\n")


def test_the_card_of_a_dangerous_disagreement_says_all_roles_are_paused(feature_pkg):
    code, out = run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "security-engineer",
                       "--artifacts", "canon:SECURITY.md", "--question", "q")
    assert code == 0 and "### Paused\n\nAll Roles (a dangerous disagreement is open).\n" in out, out
    assert "dangerous escalation" not in out


@pytest.mark.parametrize("damage", ["missing", "not-json", "no-roles"])
def test_a_roster_that_cannot_be_read_names_no_path_and_no_python_message(feature_pkg, tmp_path, monkeypatch,
                                                                          damage):
    """The plugin's own roster: a fixed sentence and the way on, with neither its full path nor Python's words."""
    folder = tmp_path / "zzmarkerzz-plugin"
    folder.mkdir()
    roster = folder / "roster.json"
    if damage == "not-json":
        roster.write_text("{ not json", encoding="utf-8")
    elif damage == "no-roles":
        roster.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(escalation, "ROSTER_PATH", roster)
    code, out = run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "technical-architect",
                       "--artifacts", "canon:ARCHITECTURE.md", "--question", "q")
    assert (code, out) == (1, "error: Masterwork could not read the plugin's own files (roster.json). Reinstall the "
                              "plugin, then run the command again.\n")
    for leak in ("zzmarkerzz", str(tmp_path), "No such file", "Expecting", "Errno", "roles' mapping"):
        assert leak not in out, leak


def test_cli_paused_lists_roles(feature_pkg):
    run_mw(feature_pkg, "escalation", "open", "export-csv", "--roles", "visual-designer",
           "--artifacts", "canon:DESIGN.md#palette", "--question", "q")
    code, out = run_mw(feature_pkg, "escalation", "paused-roles", "export-csv")
    assert code == 0 and out.split() == ["accessibility-specialist", "visual-designer"]


@pytest.mark.parametrize("ref", ["package:spec.md", "package:ghost/x.md", "package:technical-architect"])
def test_open_refuses_package_ref_without_role_directory(feature_pkg, ref):
    with pytest.raises(GuardError, match="no Role owns it.*Role directory"):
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


# --- who owns a file in the package: read from the plugin's roster ---

def test_the_production_plan_is_owned_by_the_production_planner(roster, index):
    for ref in ("package:production-plan.md", "package:production-plan.md#store",
                "package:production-planner/notes.md", "package:production-planner/set-aside-plan-1.md"):
        assert escalation._owner_of(roster, index, refs.parse(ref)) == "production-planner", ref
    assert escalation._owner_of(roster, index, refs.parse("package:technical-architect/design.md")) == (
        "technical-architect")
    assert escalation._owner_of(roster, index, refs.parse("canon:SECURITY.md#threats")) == "security-engineer"


def test_a_disagreement_over_the_plan_is_internal_and_the_planner_settles_it(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect", "production-planner"],
                        ["package:production-plan.md#store"], "Is this task too large?",
                        ["technical-architect: split it in two", "production-planner: one task is enough"])
    assert (e.id, e.klass) == ("E-001", "internal")
    with pytest.raises(GuardError, match="'technical-architect' does not own package:production-plan.md#store"):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "split it")
    with pytest.raises(GuardError, match="'workshop-facilitator' does not own"):
        escalation.settle_internal(feature_pkg, "export-csv", e.id, "workshop-facilitator", "split it")
    assert escalation.settle_internal(feature_pkg, "export-csv", e.id, "production-planner",
                                      "one task").status == "resolved"


def test_a_disagreement_over_the_plan_naming_the_security_engineer_is_dangerous(roster, index):
    assert escalation.classify(roster, index, ["security-engineer", "production-planner"],
                               ["package:production-plan.md"]) == "dangerous"
    assert escalation.classify(roster, index, ["production-planner"],
                               ["package:security-engineer/review.md"]) == "dangerous"
    assert escalation.classify(roster, index, ["production-planner", "technical-architect"],
                               ["package:production-plan.md"]) == "internal"
    # the plan is not a file users see, so the Planner's ownership never makes a card user-facing
    assert escalation.classify(roster, index, ["production-planner", "experience-designer"],
                               ["package:production-plan.md"]) == "internal"


@pytest.mark.parametrize("ref", ["package:spec.md", "package:spec.md#scope", "package:decision-log.md",
                                 "package:adrs/01-a-decision.md", "package:package.md",
                                 "package:canon/SECURITY.md", "package:workshop-facilitator/notes.md",
                                 "package:factory/store/card.md", "package:production-plan.mdx",
                                 "package:production-planner"])
def test_spec_decision_log_and_adrs_still_have_no_owner(feature_pkg, ref):
    with pytest.raises(GuardError, match="no Role owns it"):
        escalation.open(feature_pkg, "export-csv", ["technical-architect"], [ref], "q", [])
    assert package.load(feature_pkg, "export-csv").escalations == []


@pytest.mark.parametrize("ref", ["package:production-plan.md/../spec.md",
                                 "package:production-planner/../decision-log.md",
                                 "package:technical-architect//design.md", "package:./technical-architect/x.md",
                                 "package:technical-architect/x.md/", "package:/production-plan.md",
                                 "canon:./SECURITY.md", "canon:decisions/../SECURITY.md"])
def test_a_reference_with_an_empty_dot_or_dotdot_part_is_refused_before_ownership(feature_pkg, roster, index, ref,
                                                                                  monkeypatch):
    monkeypatch.setattr(escalation, "_package_owner", lambda *a: pytest.fail("ownership was looked up"))
    monkeypatch.setattr(escalation, "_canon_entry", lambda *a: pytest.fail("the index was looked up"))
    with pytest.raises(GuardError, match=r"has an empty, \. or \.\. part, so it does not name one file clearly\. Write"):
        escalation.open(feature_pkg, "export-csv", ["technical-architect"], [ref], "q", [])
    with pytest.raises(GuardError, match=r"has an empty, \. or \.\. part, so it does not name one file clearly\. Write"):
        escalation.classify(roster, index, ["technical-architect"], [ref])
    assert package.load(feature_pkg, "export-csv").escalations == []


def test_ownership_comes_only_from_the_plugin_roster(feature_pkg, monkeypatch):
    monkeypatch.undo()  # the shipped roster, not the test's copy of it
    assert escalation.ROSTER_PATH == Path(escalation.__file__).resolve().parent / "roster.json"
    planted = '{"roles": {"technical-architect": {"artifacts": ["package:spec.md", "package:"], "reads": []}}}'
    pdir = package.dir_for(feature_pkg, "export-csv")
    for folder in (feature_pkg, feature_pkg / ".masterwork", feature_pkg / "masterwork", pdir,
                   pdir / "technical-architect"):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "roster.json").write_text(planted)
    with pytest.raises(GuardError, match="no Role owns it"):
        escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["package:spec.md"], "q", [])


# --- stage files: owned by the Role of their stage, once that Role is in the roster ---

import json  # noqa: E402

STAGE_ROLES = {"engineer": "build", "test-engineer": "test", "code-reviewer": "review"}


@pytest.fixture
def with_stage_roles(tmp_path, monkeypatch, roster):
    """The roster as it will be once the three building Roles are released."""
    for rid, stage in STAGE_ROLES.items():
        roster[rid] = {"name": rid, "half": "factory", "disciplines": ["Software Engineering"], "dangerous": False,
                       "tier": "balanced", "mode": "proposal", "reads": [],
                       "artifacts": ["package:factory/*/%s.md" % stage, "package:%s/" % rid]}
    path = tmp_path / "roster.json"
    path.write_text(json.dumps({"schema_version": 1, "roles": roster}), encoding="utf-8")
    monkeypatch.setattr(escalation, "ROSTER_PATH", path)
    return roster


def test_each_stage_file_is_owned_by_its_stage_role(with_stage_roles, index):
    for rid, stage in STAGE_ROLES.items():
        for task in ("store", "export-format", "a1"):
            ref = refs.parse("package:factory/%s/%s.md" % (task, stage))
            assert escalation._owner_of(with_stage_roles, index, ref) == rid, ref
        assert escalation._owner_of(with_stage_roles, index, refs.parse("package:%s/notes.md" % rid)) == rid
    assert escalation.classify(with_stage_roles, index, ["technical-architect"],
                               ["package:factory/store/build.md"]) == "internal"


@pytest.mark.parametrize("path", [
    "factory/", "factory/store/", "factory/store", "factory/build.md", "factory/store/x/build.md",
    "factory/Store/build.md", "factory/-store/build.md", "factory/*/build.md", "factory/store/card.md",
    "factory/store/before-3.json", "factory/store/changes-3.json", "factory/store/outside-3.json",
    "factory/store/unrecorded-3.json", "factory/store/package-reviewed.md", "factory/package/human-approval.md",
    "factory/store/build.md.bak", "factory/store/Build.md", "other/store/build.md", "x/factory/store/build.md"])
def test_the_stage_pattern_owns_only_a_task_id_part(with_stage_roles, path):
    assert escalation._package_owner(with_stage_roles, refs.Ref("package", path)) is None, path


def test_the_shipped_roster_owns_each_stage_file_a_role_works(roster):
    for rid, stage in STAGE_ROLES.items():
        assert escalation._package_owner(roster, refs.Ref("package", "factory/store/%s.md" % stage)) == rid
        assert escalation.stage_owner(stage, roster) == rid
    assert escalation.stage_owner("package-review", roster) == "spec-reviewer"
    assert escalation.stage_owner("human-approval", roster) is None
    assert sorted(item for entry in roster.values() for item in entry["artifacts"] if "*" in item) == [
        "package:factory/*/build.md", "package:factory/*/integration.md", "package:factory/*/package-review.md",
        "package:factory/*/privacy-review.md", "package:factory/*/review.md", "package:factory/*/security-review.md",
        "package:factory/*/security-screen.md", "package:factory/*/test.md"]


def test_the_refusal_names_stage_files_in_one_phrase_and_never_shows_a_star(feature_pkg, with_stage_roles):
    with pytest.raises(GuardError) as exc:
        escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["package:spec.md"], "q", [])
    said = str(exc.value)
    assert said.startswith(
        "package:spec.md cannot be settled, because no Role owns it. In --artifacts, name "
        "package:production-plan.md, or package:factory/<task>/<stage>.md, where <stage> is build, integration, package-review, privacy-review, "
        "review, security-review, security-screen or test, or a path under a Role "
        "directory, package:<role-id>/<path>, where <role-id> is one of accessibility-specialist, code-reviewer, "
        "engineer, ")
    assert "*" not in said


def test_escalation_appends_through_the_one_log_function(feature_pkg, monkeypatch):
    from masterwork import screening

    seen = []
    real = screening.append_log

    def spy(root, slug, text):
        seen.append(text)
        return real(root, slug, text)

    monkeypatch.setattr(screening, "append_log", spy)
    assert not hasattr(escalation, "_append_log")
    run_mw(feature_pkg, "package", "advance", "export-csv", "shaping")
    e = escalation.open(feature_pkg, "export-csv", ["technical-architect"], ["canon:ARCHITECTURE.md"], "q", ["a: b"])
    escalation.settle_internal(feature_pkg, "export-csv", e.id, "technical-architect", "keep it")
    assert seen[0].startswith("## %s: q" % e.id)
    assert seen[1].startswith("## %s resolved" % e.id)
    log = (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text(encoding="utf-8")
    assert "\n\n## %s resolved\n" % e.id in log
