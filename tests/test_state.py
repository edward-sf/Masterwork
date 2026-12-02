from __future__ import annotations

from pathlib import Path

import pytest

from conftest import card, git_state, run_mw
from masterwork import GuardError, canon, canonedit, escalation, package, plan, screening, state

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def adoption_pkg(initialized):
    code, out = run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    return initialized


def ready(root, slug="export-csv"):
    state.advance(root, slug, "shaping")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, slug, r, "clear", "ok")


def read_plan(root, slug="export-csv"):
    """Record a clear security read of the plan, when the package has one: approval needs it."""
    if (package.dir_for(root, slug) / "production-plan.md").exists():
        screening.plan_read(root, slug, "clear", "ok")


def edit_spec(root, slug, text):
    f = package.dir_for(root, slug) / "spec.md"
    f.write_text(text, encoding="utf-8")


def refusal(root, slug, to="approved"):
    with pytest.raises(GuardError) as exc:
        state.advance(root, slug, to)
    return str(exc.value)


def test_approval_needs_no_record(feature_pkg):
    ready(feature_pkg)
    m = state.advance(feature_pkg, "export-csv", "approved")
    assert m.approved_spec_sha256 == package.spec_sha256(feature_pkg, "export-csv")


def test_open_escalation_blocks_approval(feature_pkg):
    ready(feature_pkg)
    escalation.open(feature_pkg, "export-csv", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", [])
    with pytest.raises(GuardError, match="E-001"):
        state.advance(feature_pkg, "export-csv", "approved")


def test_unscreened_blocks_approval(feature_pkg):
    state.advance(feature_pkg, "export-csv", "shaping")
    with pytest.raises(GuardError, match="security-engineer"):
        state.advance(feature_pkg, "export-csv", "approved")


def test_all_failures_reported_together(feature_pkg):
    state.advance(feature_pkg, "export-csv", "shaping")
    msg = refusal(feature_pkg, "export-csv")
    assert "security-engineer" in msg and "privacy-engineer" in msg


def test_adoption_undecided_blocks(adoption_pkg):
    ready(adoption_pkg, "adopt")
    msg = refusal(adoption_pkg, "adopt")
    assert "undecided" in msg and "DESIGN.md" in msg


def test_conflicting_package_blocks(feature_pkg):
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:DESIGN.md#palette")
    code, out = run_mw(feature_pkg, "package", "create", "other", "--kind", "feature", "--title", "Other")
    assert code == 0, out
    canonedit.declare_amendment(feature_pkg, "other", "canon:DESIGN.md#palette")
    ready(feature_pkg)
    assert "other" in refusal(feature_pkg, "export-csv")


def test_illegal_transition_names_allowed(feature_pkg):
    for to in ("finished", "approved", "in_production"):  # nothing skips shaping
        with pytest.raises(GuardError, match="allowed next: shaping$"):
            state.advance(feature_pkg, "export-csv", to)


def test_states(feature_pkg):
    assert state.STATES == ("draft", "shaping", "approved", "in-production", "finished", "abandoned")


@pytest.mark.parametrize("to", ["finished", "approved", "in-production"])
def test_finished_package_cannot_advance(feature_pkg, to):
    to_approved(feature_pkg)
    assert refusal(feature_pkg, "export-csv", to) == (
        "cannot move package export-csv from approved to %s; allowed next: none (start production with "
        "mw production start export-csv if it has a plan, or finish it with mw package finish export-csv)" % to)
    assert package.load(feature_pkg, "export-csv").state == "approved"


# --- the production plan is fixed at approval, with the spec ---

PLAN = "---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n---\nprose\n\n" + card("a")


def write_plan(root, text=PLAN, slug="export-csv"):
    f = package.dir_for(root, slug) / "production-plan.md"
    f.write_text(text, encoding="utf-8")
    return f


def test_approval_records_that_there_was_no_plan(feature_pkg):
    to_approved(feature_pkg)
    assert package.load(feature_pkg, "export-csv").approved_plan_sha256 is None
    state.assert_plan_frozen(feature_pkg, package.load(feature_pkg, "export-csv"))


def test_approval_records_the_plan_hash(feature_pkg):
    write_plan(feature_pkg)
    to_approved(feature_pkg)
    m = package.load(feature_pkg, "export-csv")
    assert m.approved_plan_sha256 == plan.sha256(feature_pkg, "export-csv") and len(m.approved_plan_sha256) == 64
    state.assert_plan_frozen(feature_pkg, m)


def test_a_plan_with_problems_blocks_approval(feature_pkg):
    write_plan(feature_pkg, PLAN.replace("format: standard", "format: nope"))
    ready(feature_pkg)
    read_plan(feature_pkg)
    msg = refusal(feature_pkg, "export-csv")
    assert msg.startswith("production-plan.md cannot be used yet.") and "task a: its format is not one" in msg
    m = package.load(feature_pkg, "export-csv")
    assert (m.state, m.approved_spec_sha256, m.approved_plan_sha256) == ("shaping", None, None)


def _frozen_refusal(root):
    with pytest.raises(GuardError) as exc:
        state.assert_plan_frozen(root, package.load(root, "export-csv"))
    return str(exc.value)


def test_a_plan_edited_after_approval_is_refused(feature_pkg):
    f = write_plan(feature_pkg)
    to_approved(feature_pkg)
    f.write_text(PLAN + "more prose\n")
    assert _frozen_refusal(feature_pkg) == (
        "production-plan.md changed since the spec was approved. Put it back as it was, or amend the package with "
        "mw package amend export-csv --reason '<why>' and get the spec approved again.")


def test_a_plan_deleted_after_approval_is_refused(feature_pkg):
    f = write_plan(feature_pkg)
    to_approved(feature_pkg)
    f.unlink()
    assert _frozen_refusal(feature_pkg) == (
        "production-plan.md was there when the spec was approved, but it is gone. Put it back as it was, or amend "
        "the package with mw package amend export-csv --reason '<why>' and get the spec approved again without a "
        "plan.")


def test_a_plan_added_after_approval_is_refused(feature_pkg):
    to_approved(feature_pkg)
    write_plan(feature_pkg)
    assert _frozen_refusal(feature_pkg) == (
        "production-plan.md was not there when the spec was approved, so it was added afterwards. Remove it, or "
        "amend the package with mw package amend export-csv --reason '<why>' and get the spec approved again with "
        "the plan.")


def test_amend_clears_the_plan_hash(feature_pkg):
    write_plan(feature_pkg)
    to_approved(feature_pkg)
    assert state.amend(feature_pkg, "export-csv", "more").approved_plan_sha256 is None


def test_changes_are_written_to_disk_without_a_commit(feature_pkg):
    before = git_state(feature_pkg)
    to_approved(feature_pkg)
    state.amend(feature_pkg, "export-csv", "more")
    assert git_state(feature_pkg) == before


def test_amend_returns_to_shaping(feature_pkg):
    ready(feature_pkg)
    state.advance(feature_pkg, "export-csv", "approved")
    m = state.amend(feature_pkg, "export-csv", "Add TSV too")
    assert (m.state, m.approved_spec_sha256) == ("shaping", None)
    assert "Add TSV too" in (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text()


@pytest.mark.parametrize("reached", ["draft", "shaping"])
def test_amend_from_wrong_state_refused(feature_pkg, reached):
    if reached == "shaping":
        state.advance(feature_pkg, "export-csv", reached)
    with pytest.raises(GuardError, match="only an approved package can be amended"):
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
    read_plan(root, slug)
    state.advance(root, slug, "approved")


def test_amend_resets_screening(feature_pkg):
    to_approved(feature_pkg)
    m = state.amend(feature_pkg, "export-csv", "more")
    assert m.screening == {"security-engineer": "pending", "privacy-engineer": "pending"}


def test_amend_keeps_not_applicable_screening(initialized):
    code, out = run_mw(initialized, "package", "create", "np", "--kind", "feature", "--title", "T")
    assert code == 0, out
    m = package.load(initialized, "np")
    m.screening["privacy-engineer"] = "n/a"
    package.save(initialized, m)
    state.advance(initialized, "np", "shaping")
    screening.record(initialized, "np", "security-engineer", "clear", "ok")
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
    state.advance(root, "adopt", "approved")
    calls = {
        "set_state": lambda: canonedit.set_state(root, "adopt", "DESIGN.md", "present"),
        "declare": lambda: canonedit.declare_amendment(root, "adopt", "canon:DESIGN.md#palette"),
        "record": lambda: screening.record(root, "adopt", "security-engineer", "clear", "n"),
        "reviewed": lambda: screening.reviewed(root, "adopt", "security-engineer", "n"),
        "open": lambda: escalation.open(root, "adopt", ["visual-designer"], ["canon:DESIGN.md#palette"], "q", []),
    }
    with pytest.raises(GuardError, match="mw package amend adopt --reason") as exc:
        calls[mutation]()
    assert "approved" in str(exc.value)


def test_dangerous_open_blocks_every_advance_until_resolved(feature_pkg):
    e = escalation.open(feature_pkg, "export-csv", ["security-engineer"], ["canon:SECURITY.md"], "q", [])
    with pytest.raises(GuardError) as exc:
        state.advance(feature_pkg, "export-csv", "shaping")
    command = "mw escalation resolve export-csv %s --decision '<the human's answer>'" % e.id
    assert e.id in str(exc.value) and command in str(exc.value)
    escalation.resolve(feature_pkg, "export-csv", e.id, "fine")
    assert state.advance(feature_pkg, "export-csv", "shaping").state == "shaping"


# --- a dangerous artifact marked not applicable needs a human at the gate (final review I3) ---

def edit_index(root, index, **states):
    """Change artifact states by editing an index file directly, as a file tool would."""
    entries = canon.load_index(index)
    for name, value in states.items():
        entry = canon.entry(entries, name + ".md")
        entry.state, entry.reason = value, "not needed" if value == "not-applicable" else None
    canon.save_index(index, entries)


def drafted_index(root, slug):
    return package.dir_for(root, slug) / "canon" / "index.md"


def adoption_ready(root, **states):
    wanted = {f: "present" for f in ("PRODUCT", "ARCHITECTURE", "SECURITY", "EXPERIENCE", "DESIGN",
                                     "ACCESSIBILITY", "PRIVACY")}
    wanted.update(states)
    edit_index(root, drafted_index(root, "adopt"), **wanted)
    ready(root, "adopt")


def settle(root, slug, file):
    esc = escalation.open(root, slug, ["technical-architect"], ["canon:%s" % file], "needed?", [])
    escalation.resolve(root, slug, esc.id, "not needed")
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
    message = refusal(adoption_pkg, "adopt")
    assert "PRIVACY.md" in message and "SECURITY.md" not in message
    settle(adoption_pkg, "adopt", "PRIVACY.md")
    assert state.advance(adoption_pkg, "adopt", "approved").state == "approved"


def test_non_dangerous_artifacts_need_no_escalation(adoption_pkg):
    adoption_ready(adoption_pkg, DESIGN="not-applicable", EXPERIENCE="not-applicable")
    assert state.advance(adoption_pkg, "adopt", "approved").state == "approved"


# --- a plan is agreed only with its security read ---

NO_READ = ("the production plan has not had its security read. After the Security Engineer reads it, run "
           "mw screening plan-read export-csv <clear|flagged> '<note>'")
CHANGED = ("the production plan changed after its security read, so the read no longer covers it. Have the Security "
           "Engineer read the plan again, then run mw screening plan-read export-csv <clear|flagged> '<note>'")
FLAGGED = ("the Security Engineer flagged the production plan. After a full review, run mw screening plan-read "
           "export-csv reviewed '<note>'")


def _approve(root):
    with pytest.raises(GuardError) as exc:
        state.advance(root, "export-csv", "approved")
    assert package.load(root, "export-csv").state == "shaping"
    return str(exc.value)


def test_approval_is_refused_without_a_plan_read(feature_pkg):
    write_plan(feature_pkg)
    state.advance(feature_pkg, "export-csv", "shaping")
    assert _approve(feature_pkg) == "; ".join(
        ["privacy-engineer has not screened the package", "security-engineer has not screened the package", NO_READ])
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, "export-csv", r, "clear", "ok")
    assert _approve(feature_pkg) == NO_READ
    assert run_mw(feature_pkg, "package", "advance", "export-csv", "approved") == (2, "refused: %s\n" % NO_READ)


def test_approval_is_refused_after_the_plan_changed_since_its_read(feature_pkg):
    f = write_plan(feature_pkg)
    ready(feature_pkg)
    screening.plan_read(feature_pkg, "export-csv", "clear", "n")
    f.write_text(PLAN.replace("prose", "other prose"), encoding="utf-8")
    assert _approve(feature_pkg) == CHANGED


def test_a_flagged_read_blocks_until_reviewed(feature_pkg):
    write_plan(feature_pkg)
    ready(feature_pkg)
    screening.plan_read(feature_pkg, "export-csv", "flagged", "n")
    assert _approve(feature_pkg) == FLAGGED
    screening.plan_read(feature_pkg, "export-csv", "reviewed", "n")
    assert state.advance(feature_pkg, "export-csv", "approved").state == "approved"


def test_a_new_read_allows_approval(feature_pkg):
    f = write_plan(feature_pkg)
    ready(feature_pkg)
    screening.plan_read(feature_pkg, "export-csv", "clear", "n")
    f.write_text(PLAN.replace("prose", "other prose"), encoding="utf-8")
    assert _approve(feature_pkg) == CHANGED
    screening.plan_read(feature_pkg, "export-csv", "clear", "n")
    m = state.advance(feature_pkg, "export-csv", "approved")
    assert m.approved_plan_sha256 == m.plan_read["sha256"] == plan.sha256(feature_pkg, "export-csv")


def test_after_an_amend_the_plan_read_no_longer_counts(feature_pkg):
    write_plan(feature_pkg)
    ready(feature_pkg)
    screening.plan_read(feature_pkg, "export-csv", "clear", "n")
    state.advance(feature_pkg, "export-csv", "approved")
    assert run_mw(feature_pkg, "package", "amend", "export-csv", "--reason", "more") == (
        0, "package export-csv returned to shaping\nthe security read of the plan no longer counts, because the "
           "package went back to shaping. The plan needs a new read.\n")
    assert package.load(feature_pkg, "export-csv").plan_read is None
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, "export-csv", r, "clear", "ok")
    assert _approve(feature_pkg) == NO_READ  # the plan is as it was, and still needs a new read


def test_amending_a_package_with_no_read_says_nothing_about_one(feature_pkg):
    to_approved(feature_pkg)
    assert run_mw(feature_pkg, "package", "amend", "export-csv", "--reason", "more") == (
        0, "package export-csv returned to shaping\n")


def test_a_package_without_a_plan_needs_no_plan_read(feature_pkg):
    to_approved(feature_pkg)
    m = package.load(feature_pkg, "export-csv")
    assert (m.state, m.plan_read) == ("approved", None)


def test_approval_is_refused_while_an_adoption_is_open(feature_pkg):
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:DESIGN.md#palette")
    code, out = run_mw(feature_pkg, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    ready(feature_pkg)
    assert "amendment conflicts with open package adopt" in refusal(feature_pkg, "export-csv")
    ready(feature_pkg, "adopt")
    assert "amendment conflicts with open package export-csv" in refusal(feature_pkg, "adopt")
