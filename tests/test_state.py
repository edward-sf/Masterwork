from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, canon, canonedit, escalation, gitops, hooks, package, screening, state
from masterwork.project import paths

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def adoption_pkg(initialized):
    code, out = run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    return initialized


@pytest.fixture
def bugfix_pkg(initialized):
    code, out = run_mw(initialized, "package", "create", "fix-it", "--kind", "bugfix", "--title", "Fix it")
    assert code == 0, out
    return initialized


def ready(root, slug="export-csv"):
    state.advance(root, slug, "shaping")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, slug, r, "clear", "ok")


def approve(root, slug):
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit", "prompt": "/masterwork:approve-package %s" % slug,
                     "cwd": str(root)})


def edit_spec(root, slug, text):
    f = package.dir_for(root, slug) / "spec.md"
    f.write_text(text, encoding="utf-8")
    gitops.commit_paths(root, [f], "test: edit spec")


def refusal(root, slug, to="approved"):
    with pytest.raises(GuardError) as exc:
        state.advance(root, slug, to)
    return str(exc.value)


def test_approval_requires_human_record(feature_pkg):
    ready(feature_pkg)
    with pytest.raises(GuardError, match="approve-package"):
        state.advance(feature_pkg, "export-csv", "approved")
    approve(feature_pkg, "export-csv")
    m = state.advance(feature_pkg, "export-csv", "approved")
    assert m.approved_spec_sha256 == package.spec_sha256(feature_pkg, "export-csv")
    assert gitops.run(feature_pkg, "log", "-1", "--format=%s").strip() == \
        "masterwork: export-csv advance shaping → approved"
    assert gitops.is_clean(feature_pkg)


def test_spec_edited_after_approval_record_refused(feature_pkg):
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    edit_spec(feature_pkg, "export-csv", "changed")
    assert "spec.md changed since the approval was recorded" in refusal(feature_pkg, "export-csv")


def test_open_escalation_blocks_approval(feature_pkg):
    ready(feature_pkg)
    escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    approve(feature_pkg, "export-csv")
    with pytest.raises(GuardError, match="E-001"):
        state.advance(feature_pkg, "export-csv", "approved")


def test_unscreened_blocks_approval(feature_pkg):
    state.advance(feature_pkg, "export-csv", "shaping")
    approve(feature_pkg, "export-csv")
    with pytest.raises(GuardError, match="security-engineer"):
        state.advance(feature_pkg, "export-csv", "approved")


def test_all_failures_reported_together(feature_pkg):
    state.advance(feature_pkg, "export-csv", "shaping")
    msg = refusal(feature_pkg, "export-csv")
    assert "security-engineer" in msg and "privacy-engineer" in msg
    assert "run /masterwork:approve-package" in msg and "approve-package export-csv" not in msg


def test_adoption_undecided_blocks(adoption_pkg):
    ready(adoption_pkg, "adopt")
    approve(adoption_pkg, "adopt")
    msg = refusal(adoption_pkg, "adopt")
    assert "undecided" in msg and "DESIGN.md" in msg


def test_conflicting_package_blocks(feature_pkg):
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:DESIGN.md#palette")
    gitops.checkout(feature_pkg, "main")
    code, out = run_mw(feature_pkg, "package", "create", "other", "--kind", "feature", "--title", "Other")
    assert code == 0, out
    canonedit.declare_amendment(feature_pkg, "other", "canon:DESIGN.md#palette")
    gitops.checkout(feature_pkg, "masterwork/export-csv")
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    assert "other" in refusal(feature_pkg, "export-csv")


def test_illegal_transition_names_allowed(feature_pkg):
    with pytest.raises(GuardError, match="shaping"):
        state.advance(feature_pkg, "export-csv", "delivered")
    with pytest.raises(GuardError, match="shaping"):
        state.advance(feature_pkg, "export-csv", "in_production")  # feature cannot skip approval


def test_advance_off_branch_refused(feature_pkg):
    gitops.checkout(feature_pkg, "main")
    with pytest.raises(GuardError, match="resume-package"):
        state.advance(feature_pkg, "export-csv", "shaping")


def test_approved_to_in_production_and_frozen(feature_pkg):
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    state.advance(feature_pkg, "export-csv", "approved")
    edit_spec(feature_pkg, "export-csv", "sneaky")
    with pytest.raises(GuardError, match="amend-package"):
        state.advance(feature_pkg, "export-csv", "in_production")


def test_approved_to_in_production(feature_pkg):
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    state.advance(feature_pkg, "export-csv", "approved")
    assert state.advance(feature_pkg, "export-csv", "in_production").state == "in_production"


def test_bugfix_skips_approval_when_internal(bugfix_pkg):
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(bugfix_pkg, "fix-it", r, "clear", "ok")
    assert state.advance(bugfix_pkg, "fix-it", "in_production").state == "in_production"


def test_bugfix_needs_screening(bugfix_pkg):
    assert "security-engineer" in refusal(bugfix_pkg, "fix-it", "in_production")


def test_bugfix_non_internal_escalation_blocks(bugfix_pkg):
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(bugfix_pkg, "fix-it", r, "clear", "ok")
    escalation.open(bugfix_pkg, "fix-it", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    msg = refusal(bugfix_pkg, "fix-it", "in_production")
    assert "E-001" in msg


def test_amend_returns_to_shaping(feature_pkg):
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    state.advance(feature_pkg, "export-csv", "approved")
    m = state.amend(feature_pkg, "export-csv", "Add TSV too")
    assert (m.state, m.approved_spec_sha256) == ("shaping", None)
    assert "Add TSV too" in (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text()
    assert gitops.run(feature_pkg, "log", "-1", "--format=%s").strip() == "masterwork: export-csv amend"
    assert gitops.is_clean(feature_pkg)


def test_amend_from_wrong_state_refused(feature_pkg):
    with pytest.raises(GuardError):
        state.amend(feature_pkg, "export-csv", "x")


def test_cli_refusal_exit_code(feature_pkg):
    code, out = run_mw(feature_pkg, "package", "advance", "export-csv", "approved")
    assert code == 2 and out.startswith("refused:")


def test_cli_advance_and_amend(feature_pkg):
    code, out = run_mw(feature_pkg, "package", "advance", "export-csv", "shaping")
    assert code == 0, out
    code, out = run_mw(feature_pkg, "package", "amend", "export-csv", "--reason", "r")
    assert code == 2 and out.startswith("refused:")


def to_approved(root, slug="export-csv"):
    ready(root, slug)
    approve(root, slug)
    state.advance(root, slug, "approved")


def test_old_approval_not_reused_after_amend(feature_pkg):
    to_approved(feature_pkg)
    state.amend(feature_pkg, "export-csv", "more")
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:DESIGN.md#palette")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, "export-csv", r, "clear", "ok")
    msg = refusal(feature_pkg, "export-csv")
    assert "/masterwork:approve-package (a new approval is needed after the amendment)" in msg
    approve(feature_pkg, "export-csv")
    assert state.advance(feature_pkg, "export-csv", "approved").state == "approved"


def test_amend_resets_screening(feature_pkg):
    to_approved(feature_pkg)
    m = state.amend(feature_pkg, "export-csv", "more")
    assert m.screening == {"security-engineer": "pending", "privacy-engineer": "pending"}
    assert m.amended_after == "A-001"


def test_amend_keeps_not_applicable_screening(initialized):
    code, out = run_mw(initialized, "package", "create", "np", "--kind", "feature", "--title", "T")
    assert code == 0, out
    m = package.load(initialized, "np")
    m.screening["privacy-engineer"] = "n/a"
    package.save(initialized, m)
    gitops.commit_paths(initialized, [package.dir_for(initialized, "np") / "package.md"], "test: n/a")
    state.advance(initialized, "np", "shaping")
    screening.record(initialized, "np", "security-engineer", "clear", "ok")
    approve(initialized, "np")
    state.advance(initialized, "np", "approved")
    assert state.amend(initialized, "np", "more").screening["privacy-engineer"] == "n/a"


@pytest.mark.parametrize("mutation", ["set_state", "declare", "record", "reviewed", "open"])
def test_shaping_mutations_refused_when_approved(adoption_pkg, mutation):
    root = adoption_pkg
    state.advance(root, "adopt", "shaping")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, "adopt", r, "clear", "ok")
    for f in [e.file for e in escalation.effective_index(root, "adopt") if e.state == "undecided"]:
        canonedit.set_state(root, "adopt", f, "present")
    approve(root, "adopt")
    state.advance(root, "adopt", "approved")
    calls = {
        "set_state": lambda: canonedit.set_state(root, "adopt", "DESIGN.md", "present"),
        "declare": lambda: canonedit.declare_amendment(root, "adopt", "canon:DESIGN.md#palette"),
        "record": lambda: screening.record(root, "adopt", "security-engineer", "clear", "n"),
        "reviewed": lambda: screening.reviewed(root, "adopt", "security-engineer", "n"),
        "open": lambda: escalation.open(root, "adopt", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", []),
    }
    with pytest.raises(GuardError, match="amend-package adopt") as exc:
        calls[mutation]()
    assert "approved" in str(exc.value)


def test_dangerous_open_blocks_every_advance_until_resolved(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["security-engineer"], ["canon:SECURITY.md"], "q", [])
    with pytest.raises(GuardError) as exc:
        state.advance(feature_pkg, "export-csv", "shaping")
    assert e.id in str(exc.value) and "/masterwork:resolve-escalation %s" % e.id in str(exc.value)
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit",
                     "prompt": "/masterwork:resolve-escalation %s fine" % e.id, "cwd": str(feature_pkg)})
    assert state.advance(feature_pkg, "export-csv", "shaping").state == "shaping"


# --- a dangerous artifact marked not applicable needs a human at the gate (final review I3) ---

def edit_index(root, index, **states):
    """Change artifact states by editing an index file directly, as a file tool would."""
    entries = canon.load_index(index)
    for name, value in states.items():
        entry = canon.entry(entries, name + ".md")
        entry.state, entry.reason = value, "not needed" if value == "not-applicable" else None
    canon.save_index(index, entries)
    gitops.commit_paths(root, [index], "test: edit index")


def drafted_index(root, slug):
    return package.dir_for(root, slug) / "canon" / "index.md"


def adoption_ready(root, **states):
    wanted = {f: "present" for f in ("PRODUCT", "ARCHITECTURE", "SECURITY", "EXPERIENCE", "DESIGN",
                                     "ACCESSIBILITY", "PRIVACY")}
    wanted.update(states)
    edit_index(root, drafted_index(root, "adopt"), **wanted)
    ready(root, "adopt")
    approve(root, "adopt")


def settle(root, slug, file):
    esc = escalation.open(root, slug, ["technical-architect"], ["canon:%s" % file], "needed?", [])
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit",
                     "prompt": "/masterwork:resolve-escalation %s not needed" % esc.id, "cwd": str(root)})
    return esc.id


def test_directly_edited_dangerous_states_need_a_human_decision(adoption_pkg):
    adoption_ready(adoption_pkg, SECURITY="not-applicable", PRIVACY="not-applicable")
    message = refusal(adoption_pkg, "adopt")
    for name in ("SECURITY.md", "PRIVACY.md"):
        assert "marking %s not applicable is a dangerous decision" % name in message
    assert package.load(adoption_pkg, "adopt").state == "shaping"


def test_one_human_decision_covers_only_its_own_artifact(adoption_pkg):
    state.advance(adoption_pkg, "adopt", "shaping")
    settle(adoption_pkg, "adopt", "SECURITY.md")
    edit_index(adoption_pkg, drafted_index(adoption_pkg, "adopt"), PRODUCT="present", ARCHITECTURE="present",
               SECURITY="not-applicable", EXPERIENCE="present", DESIGN="present", ACCESSIBILITY="present",
               PRIVACY="not-applicable")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(adoption_pkg, "adopt", r, "clear", "ok")
    approve(adoption_pkg, "adopt")
    message = refusal(adoption_pkg, "adopt")
    assert "PRIVACY.md" in message and "SECURITY.md" not in message
    settle(adoption_pkg, "adopt", "PRIVACY.md")
    assert state.advance(adoption_pkg, "adopt", "approved").state == "approved"


def test_non_dangerous_artifacts_need_no_escalation(adoption_pkg):
    adoption_ready(adoption_pkg, DESIGN="not-applicable", EXPERIENCE="not-applicable")
    assert state.advance(adoption_pkg, "adopt", "approved").state == "approved"


def test_resolution_written_into_the_manifest_without_a_human_record_is_not_enough(adoption_pkg):
    state.advance(adoption_pkg, "adopt", "shaping")
    esc = escalation.open(adoption_pkg, "adopt", ["security-engineer"], ["canon:SECURITY.md"], "needed?", [])
    m = package.load(adoption_pkg, "adopt")
    m.escalations[0].status, m.escalations[0].resolution = "resolved", "not needed"
    package.save(adoption_pkg, m)
    gitops.commit_paths(adoption_pkg, [package.dir_for(adoption_pkg, "adopt") / "package.md"], "test: forge")
    edit_index(adoption_pkg, drafted_index(adoption_pkg, "adopt"), PRODUCT="present", ARCHITECTURE="present",
               SECURITY="not-applicable", EXPERIENCE="present", DESIGN="present", ACCESSIBILITY="present",
               PRIVACY="present")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(adoption_pkg, "adopt", r, "clear", "ok")
    approve(adoption_pkg, "adopt")
    assert esc.id == "E-001" and "SECURITY.md" in refusal(adoption_pkg, "adopt")


def test_feature_editing_the_project_index_needs_a_human_decision(feature_pkg):
    edit_index(feature_pkg, paths(feature_pkg).index, SECURITY="not-applicable")
    ready(feature_pkg)
    approve(feature_pkg, "export-csv")
    message = refusal(feature_pkg, "export-csv")
    assert "SECURITY.md" in message and "base branch main" in message


def test_state_already_not_applicable_on_the_base_needs_nothing_new(initialized):
    edit_index(initialized, paths(initialized).index, PRIVACY="not-applicable")
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    state.advance(initialized, "x", "shaping")
    screening.record(initialized, "x", "security-engineer", "clear", "ok")
    approve(initialized, "x")
    assert state.advance(initialized, "x", "approved").state == "approved"


def test_a_base_that_is_not_a_local_branch_vouches_for_nothing(initialized):
    edit_index(initialized, paths(initialized).index, PRIVACY="not-applicable")
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    m = package.load(initialized, "x")
    m.base = "HEAD"  # a revision, not a branch: it would compare the package with itself
    package.save(initialized, m)
    gitops.commit_paths(initialized, [package.dir_for(initialized, "x") / "package.md"], "test: base")
    state.advance(initialized, "x", "shaping")
    screening.record(initialized, "x", "security-engineer", "clear", "ok")
    approve(initialized, "x")
    assert "PRIVACY.md" in refusal(initialized, "x")
