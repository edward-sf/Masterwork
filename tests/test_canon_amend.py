from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from conftest import run_mw, save_index
from masterwork import GuardError, canon, canonedit, escalation, package, project, screening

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


def resolve(root, esc_id, text="ok", slug="adopt"):
    escalation.resolve(root, slug, esc_id, text)


def test_design_not_applicable_with_reason(adoption_pkg):
    canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "not-applicable", reason="CLI, no graphical UI")
    assert state_of(adoption_pkg, "DESIGN.md") == "not-applicable"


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


def test_feature_package_drafts_index_from_project(feature_pkg):
    drafted = package.dir_for(feature_pkg, "export-csv") / "canon" / "index.md"
    assert not drafted.exists()
    canonedit.set_state(feature_pkg, "export-csv", "DESIGN.md", "not-applicable", reason="CLI only")
    assert drafted.is_file()
    assert canon.entry(canon.load_index(drafted), "DESIGN.md").state == "not-applicable"


def test_feature_privacy_leaving_na_sets_screening_pending(initialized):
    from masterwork import state
    idx = initialized / "masterwork" / "canon" / "index.md"
    entries = canon.load_index(idx)
    e = canon.entry(entries, "PRIVACY.md")
    e.state, e.reason = "not-applicable", "none"
    save_index(idx, entries)
    code, out = run_mw(initialized, "package", "create", "feat", "--kind", "feature", "--title", "Feat")
    assert code == 0, out
    assert package.load(initialized, "feat").screening["privacy-engineer"] == "n/a"
    state.advance(initialized, "feat", "shaping")
    screening.record(initialized, "feat", "security-engineer", "clear", "ok")
    canonedit.set_state(initialized, "feat", "PRIVACY.md", "present")
    assert package.load(initialized, "feat").screening["privacy-engineer"] == "pending"
    with pytest.raises(GuardError, match="privacy-engineer"):
        state.advance(initialized, "feat", "approved")


def test_feature_drafted_index_lands_at_finish_files(feature_pkg):
    canonedit.set_state(feature_pkg, "export-csv", "DESIGN.md", "present")
    drafted = package.dir_for(feature_pkg, "export-csv") / "canon"
    assert sorted(p.name for p in drafted.glob("*.md")) == ["index.md"]


def _open_dangerous(root, slug="adopt"):
    return escalation.open(root, slug, ["security-engineer"], ["canon:SECURITY.md"], "q?", [])


def test_dangerous_open_blocks_shaping(adoption_pkg):
    from masterwork import state
    e = _open_dangerous(adoption_pkg)
    cmd = "mw escalation resolve adopt %s --decision" % e.id
    for call in (lambda: canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "present"),
                 lambda: canonedit.declare_amendment(adoption_pkg, "adopt", "canon:DESIGN.md"),
                 lambda: state.advance(adoption_pkg, "adopt", "shaping")):
        with pytest.raises(GuardError) as exc:
            call()
        assert e.id in str(exc.value) and cmd in str(exc.value)
    screening.record(adoption_pkg, "adopt", "security-engineer", "clear", "ok")
    _open_dangerous(adoption_pkg)


def test_dangerous_resolution_unblocks_shaping(adoption_pkg):
    e = _open_dangerous(adoption_pkg)
    resolve(adoption_pkg, e.id)
    canonedit.set_state(adoption_pkg, "adopt", "DESIGN.md", "present")
    canonedit.declare_amendment(adoption_pkg, "adopt", "canon:DESIGN.md")


def test_dangerous_open_allows_reviewed(adoption_pkg):
    screening.record(adoption_pkg, "adopt", "security-engineer", "flagged", "x")
    _open_dangerous(adoption_pkg)
    screening.reviewed(adoption_pkg, "adopt", "security-engineer", "reviewed")


def test_dangerous_na_allowed_with_own_resolved_escalation(adoption_pkg):
    e = escalation.open(adoption_pkg, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "personal data?", [])
    resolve(adoption_pkg, e.id, "none")
    canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="none",
                        escalation_id=e.id)
    assert state_of(adoption_pkg, "PRIVACY.md") == "not-applicable"


def test_dangerous_not_applicable_requires_human(adoption_pkg):
    with pytest.raises(GuardError) as refused:
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="no personal data")
    assert str(refused.value) == ("marking PRIVACY.md not applicable is a decision for the human: open a disagreement "
                                  "on canon:PRIVACY.md with mw escalation open, then record the human's answer.")
    e = escalation.open(adoption_pkg, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"],
                        "Does it handle personal data?", [])
    with pytest.raises(GuardError):
        canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="r", escalation_id=e.id)
    resolve(adoption_pkg, e.id, "No personal data")
    canonedit.set_state(adoption_pkg, "adopt", "PRIVACY.md", "not-applicable", reason="no personal data",
                        escalation_id=e.id)
    assert package.load(adoption_pkg, "adopt").screening["privacy-engineer"] == "n/a"
    assert state_of(adoption_pkg, "PRIVACY.md") == "not-applicable"


def test_dangerous_flag_not_taken_from_drafted_index(adoption_pkg):
    drafted = package.dir_for(adoption_pkg, "adopt") / "canon" / "index.md"
    entries = canon.load_index(drafted)
    canon.entry(entries, "PRIVACY.md").dangerous = False
    save_index(drafted, entries)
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


def test_state_already_not_applicable_in_the_project_index_needs_nothing_new(initialized):
    from masterwork import state
    idx = project.paths(initialized).index
    entries = canon.load_index(idx)
    e = canon.entry(entries, "PRIVACY.md")
    e.state, e.reason = "not-applicable", "none"
    save_index(idx, entries)
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    canonedit.set_state(initialized, "x", "DESIGN.md", "present")  # drafts an index that keeps PRIVACY n/a
    state.advance(initialized, "x", "shaping")
    screening.record(initialized, "x", "security-engineer", "clear", "ok")
    assert state.advance(initialized, "x", "approved").state == "approved"


def test_a_drafted_removal_names_the_projects_documents_index(feature_pkg):
    drafted = package.dir_for(feature_pkg, "export-csv") / "canon" / "index.md"
    drafted.parent.mkdir()
    entries = canon.load_index(project.paths(feature_pkg).index)
    e = canon.entry(entries, "SECURITY.md")
    e.state, e.reason = "not-applicable", "none"
    drafted.write_text(project.paths(feature_pkg).index.read_text(encoding="utf-8"), encoding="utf-8")
    save_index(drafted, entries)
    (problem,) = escalation.unapproved_removals(feature_pkg, package.load(feature_pkg, "export-csv"))
    assert "SECURITY.md" in problem and "(it is not marked so in the project's documents index)" in problem


def test_set_state_starts_from_the_template_in_a_new_project(git_repo):
    assert run_mw(git_repo, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    canonedit.set_state(git_repo, "x", "DESIGN.md", "present")
    drafted = package.dir_for(git_repo, "x") / "canon" / "index.md"
    assert canon.entry(canon.load_index(drafted), "DESIGN.md").state == "present"
    assert not project.paths(git_repo).index.exists()


# --- starting points: what each document held when the package's draft of it was started ---

DOCUMENTS = {"index.md", "PRODUCT.md", "ARCHITECTURE.md", "SECURITY.md", "EXPERIENCE.md", "DESIGN.md",
             "ACCESSIBILITY.md", "PRIVACY.md"}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_adoption_records_every_document_at_create(initialized):
    canon_dir = project.paths(initialized).canon
    (canon_dir / "PRODUCT.md").write_text("# Product\n", encoding="utf-8")
    assert run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")[0] == 0
    baselines = package.load(initialized, "adopt").baselines
    assert set(baselines) == DOCUMENTS
    assert baselines["PRODUCT.md"] == _sha(canon_dir / "PRODUCT.md")
    assert baselines["index.md"] == _sha(canon_dir / "index.md")
    assert {baselines[f] for f in DOCUMENTS - {"PRODUCT.md", "index.md"}} == {None}


def test_a_feature_records_nothing_at_create(feature_pkg):
    assert package.load(feature_pkg, "export-csv").baselines == {}


def test_declaring_twice_keeps_the_first_starting_point(feature_pkg):
    doc = project.paths(feature_pkg).canon / "PRODUCT.md"
    doc.write_text("# First\n", encoding="utf-8")
    first = _sha(doc)
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:PRODUCT.md#goals")
    doc.write_text("# Second\n", encoding="utf-8")
    for ref in ("canon:PRODUCT.md#success", "canon:PRODUCT.md#goals"):
        canonedit.declare_amendment(feature_pkg, "export-csv", ref)
    canonedit.declare_amendment(feature_pkg, "export-csv", "canon:DESIGN.md")
    assert package.load(feature_pkg, "export-csv").baselines == {"PRODUCT.md": first, "DESIGN.md": None}


@pytest.mark.parametrize("stage", ["draft", "shaping", "approved"])
def test_baseline_is_recorded_in_any_open_state(feature_pkg, stage):
    m = package.load(feature_pkg, "export-csv")
    m.state, m.baselines = stage, {"index.md": "0" * 64}
    package.save(feature_pkg, m)
    canonedit.record_baseline(feature_pkg, "export-csv", "index.md")
    assert package.load(feature_pkg, "export-csv").baselines == {
        "index.md": _sha(project.paths(feature_pkg).index)}


@pytest.mark.parametrize("file", ["NOPE.md", "../config.yaml", "canon:PRODUCT.md", "product.md"])
def test_baseline_is_refused_for_an_unknown_file(feature_pkg, file):
    code, out = run_mw(feature_pkg, "canon", "baseline", file)
    assert code == 2 and "is not a project document" in out and "PRODUCT.md" in out, out
    assert package.load(feature_pkg, "export-csv").baselines == {}


def test_baseline_is_refused_once_finished(feature_pkg):
    m = package.load(feature_pkg, "export-csv")
    m.state = "finished"
    package.save(feature_pkg, m)
    with pytest.raises(GuardError, match="is finished"):
        canonedit.record_baseline(feature_pkg, "export-csv", "PRODUCT.md")
    m.state = "draft"
    package.save(feature_pkg, m)
    assert run_mw(feature_pkg, "package", "abandon", "export-csv")[0] == 0
    code, out = run_mw(feature_pkg, "canon", "baseline", "export-csv", "PRODUCT.md")
    assert code == 2 and "no open package named export-csv" in out, out


@pytest.mark.parametrize("value", ["baselines: nope", "baselines:\n  PRODUCT.md: 12"])
def test_unreadable_starting_points_are_a_clear_error(feature_pkg, value):
    f = package.dir_for(feature_pkg, "export-csv") / "package.md"
    f.write_text(f.read_text(encoding="utf-8").replace("baselines: {}", value), encoding="utf-8")
    code, out = run_mw(feature_pkg, "package", "status")
    assert code == 1 and "package.md" in out and "baselines" in out, out
