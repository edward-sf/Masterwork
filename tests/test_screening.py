from __future__ import annotations

import pytest

from conftest import git_state, run_mw
from masterwork import GuardError, package, screening


def test_screening_changes_no_git_state(feature_pkg):
    before = git_state(feature_pkg)
    screening.record(feature_pkg, "export-csv", "security-engineer", "flagged", "x")
    screening.reviewed(feature_pkg, "export-csv", "security-engineer", "y")
    assert git_state(feature_pkg) == before


def test_screening_outstanding_until_clear(feature_pkg):
    assert screening.outstanding(package.load(feature_pkg, "export-csv")) == ["privacy-engineer", "security-engineer"]
    screening.record(feature_pkg, "export-csv", "security-engineer", "clear", "no input handling")
    assert screening.outstanding(package.load(feature_pkg, "export-csv")) == ["privacy-engineer"]


def test_flagged_needs_review(feature_pkg):
    screening.record(feature_pkg, "export-csv", "security-engineer", "flagged", "writes files from user input")
    assert "security-engineer" in screening.outstanding(package.load(feature_pkg, "export-csv"))
    screening.reviewed(feature_pkg, "export-csv", "security-engineer", "path traversal handled")
    assert "security-engineer" not in screening.outstanding(package.load(feature_pkg, "export-csv"))
    log = (package.dir_for(feature_pkg, "export-csv") / "decision-log.md").read_text(encoding="utf-8")
    assert "Screening — security-engineer: flagged — writes files from user input" in log
    assert "Screening — security-engineer: reviewed — path traversal handled" in log


def test_record_only_from_pending(feature_pkg):
    screening.record(feature_pkg, "export-csv", "security-engineer", "flagged", "risky")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "security-engineer", "clear", "nope")
    screening.reviewed(feature_pkg, "export-csv", "security-engineer", "handled")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "security-engineer", "flagged", "again")
    screening.record(feature_pkg, "export-csv", "privacy-engineer", "clear", "none")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "privacy-engineer", "flagged", "late")
    assert package.load(feature_pkg, "export-csv").screening == {
        "security-engineer": "reviewed", "privacy-engineer": "clear"}


def test_reviewed_without_flag_refused(feature_pkg):
    with pytest.raises(GuardError):
        screening.reviewed(feature_pkg, "export-csv", "security-engineer", "x")


def test_bad_outcome_and_role_refused(feature_pkg):
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "security-engineer", "reviewed", "x")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "visual-designer", "clear", "x")


def test_not_applicable_role_refused(feature_pkg):
    m = package.load(feature_pkg, "export-csv")
    m.screening["privacy-engineer"] = "n/a"
    package.save(feature_pkg, m)
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "privacy-engineer", "clear", "x")
    assert screening.outstanding(package.load(feature_pkg, "export-csv")) == ["security-engineer"]


def test_cli_screening(feature_pkg):
    code, out = run_mw(feature_pkg, "screening", "record", "export-csv", "security-engineer", "flagged", "risky")
    assert code == 0, out
    code, out = run_mw(feature_pkg, "screening", "reviewed", "export-csv", "security-engineer", "handled")
    assert code == 0, out
    code, out = run_mw(feature_pkg, "screening", "reviewed", "export-csv", "privacy-engineer", "x")
    assert code == 2 and out.startswith("refused: ")


# --- the security read of a production plan ---

from pathlib import Path  # noqa: E402

from conftest import card  # noqa: E402
from masterwork import escalation, plan, state  # noqa: E402

SLUG = "export-csv"
PLAN = "---\nschema_version: 1\ntasks:\n  - id: a\n    format: standard\n---\nprose zzmarkerzz\n\n" + card("a")
NO_PLAN = ("refused: package export-csv has no production plan, so there is nothing to read. A plan would be at "
           ".masterwork/packages/export-csv/production-plan.md.\n")


@pytest.fixture
def with_plan(feature_pkg, monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", Path(__file__).parent / "fixtures" / "roster.json")
    (package.dir_for(feature_pkg, SLUG) / "production-plan.md").write_text(PLAN, encoding="utf-8")
    return feature_pkg


def _log(root):
    return (package.dir_for(root, SLUG) / "decision-log.md").read_text(encoding="utf-8")


def test_the_plan_read_hash_is_computed_by_mw(with_plan):
    digest = plan.sha256(with_plan, SLUG)
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "clear", "nothing  to\tnote") == (
        0, "recorded security-engineer plan read: clear\n")
    assert package.load(with_plan, SLUG).plan_read == {"outcome": "clear", "sha256": digest}
    assert "Screening — security-engineer: plan read clear — plan sha256 %s — nothing to note" % digest \
        in _log(with_plan)
    assert "zzmarkerzz" not in _log(with_plan)  # nothing of the plan is written
    text = (package.dir_for(with_plan, SLUG) / "package.md").read_text(encoding="utf-8")
    assert "nothing to note" not in text  # the note is written only to the log


def test_the_package_name_is_optional_for_plan_read(with_plan):
    assert run_mw(with_plan, "screening", "plan-read", "flagged", "a card widens the scope") == (
        0, "recorded security-engineer plan read: flagged\n")
    assert package.load(with_plan, SLUG).plan_read["outcome"] == "flagged"


def test_reviewed_needs_a_flagged_read_of_the_same_plan(with_plan):
    refusal = ("refused: the plan has not been flagged as it is now, so there is nothing to review. Only a flagged "
               "read needs a full review. Record clear or flagged instead, with mw screening plan-read export-csv "
               "<clear or flagged> '<note>'.\n")
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "reviewed", "n") == (2, refusal)
    screening.plan_read(with_plan, SLUG, "clear", "n")
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "reviewed", "n") == (2, refusal)
    screening.plan_read(with_plan, SLUG, "flagged", "n")
    f = package.dir_for(with_plan, SLUG) / "production-plan.md"
    f.write_text(PLAN.replace("prose", "other prose"), encoding="utf-8")  # another plan than the one flagged
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "reviewed", "n") == (2, refusal)
    f.write_text(PLAN, encoding="utf-8")
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "reviewed", "n") == (
        0, "recorded security-engineer plan read: reviewed\n")
    assert package.load(with_plan, SLUG).plan_read["outcome"] == "reviewed"


def test_recording_the_plan_read_is_refused_without_a_plan_outside_shaping_or_while_dangerous(with_plan):
    f = package.dir_for(with_plan, SLUG) / "production-plan.md"
    f.unlink()
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "clear", "n") == (2, NO_PLAN)
    f.write_text(PLAN, encoding="utf-8")
    state.advance(with_plan, SLUG, "shaping")
    escalation.open(with_plan, SLUG, ["security-engineer", "technical-architect"], ["canon:SECURITY.md"], "Q?",
                    ["security-engineer: no"])
    code, out = run_mw(with_plan, "screening", "plan-read", SLUG, "clear", "n")
    assert code == 2 and "dangerous" in out
    assert package.load(with_plan, SLUG).plan_read is None
    escalation.resolve(with_plan, SLUG, "E-001", "the human said no")
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(with_plan, SLUG, role, "clear", "ok")
    screening.plan_read(with_plan, SLUG, "clear", "n")
    state.advance(with_plan, SLUG, "approved")
    code, out = run_mw(with_plan, "screening", "plan-read", SLUG, "flagged", "n")
    assert code == 2 and "shaping changes are closed" in out


@pytest.mark.parametrize("word", ["ok", "Clear", "pass", "zzmarkerzz"])
def test_a_plan_read_outcome_must_be_one_of_three_words(with_plan, word):
    assert run_mw(with_plan, "screening", "plan-read", SLUG, word, "n") == (
        2, "refused: a plan read outcome must be one of: clear, flagged or reviewed\n")


def test_a_plan_read_needs_a_note_and_the_right_number_of_words(with_plan):
    assert run_mw(with_plan, "screening", "plan-read", SLUG, "clear", "  ") == (
        2, "refused: a note is required. Add one line in quotes at the end of the mw screening command, saying what "
           "was found.\n")
    code, out = run_mw(with_plan, "screening", "plan-read")
    assert code == 1 and out.startswith(
        "usage: mw screening plan-read [<package>] <clear|flagged|reviewed> <note>")


def test_help_says_what_a_plan_read_is(with_plan):
    code, out = run_mw(with_plan, "screening", "--help")
    assert code == 0 and ("record the Security Engineer's read of a package's production plan; approval needs one "
                          "that is clear or reviewed, for the plan as it is now") in " ".join(out.split())
    code, out = run_mw(with_plan, "screening", "plan-read", "--help")
    for line in ("plan-read [<package>] <clear, flagged or reviewed> <note>",
                 "Records the Security Engineer's read of the production plan. mw works out the plan's hash itself.",
                 "reviewed is allowed only after flagged, for the same plan.",
                 "Changing the plan, or amending the package, means the read no longer counts.",
                 "The note is one line in the Facilitator's own words, naming Roles or \"the human\", never people, "
                 "with no personal data, secrets or plan text."):
        assert line in out.splitlines(), line


def test_package_status_says_where_the_security_read_stands(with_plan):
    def line():
        code, out = run_mw(with_plan, "package", "status", SLUG)
        assert code == 0
        found = [ln for ln in out.splitlines() if ln.startswith("security read of the plan: ")]
        assert len(found) == 1, out
        return found[0][len("security read of the plan: "):]

    assert line() == "not recorded"
    for word in ("flagged", "reviewed"):
        screening.plan_read(with_plan, SLUG, word, "n")
        assert line() == word
    screening.plan_read(with_plan, SLUG, "clear", "n")
    assert line() == "clear"
    f = package.dir_for(with_plan, SLUG) / "production-plan.md"
    f.write_text(PLAN.replace("prose", "other prose"), encoding="utf-8")
    assert line() == "out of date (the plan changed after it was read)"
    f.unlink()
    assert "security read" not in run_mw(with_plan, "package", "status", SLUG)[1]  # no plan, no line


# --- the one decision-log append ---

from masterwork import project  # noqa: E402


def _decision_log(root):
    return package.dir_for(root, "export-csv") / "decision-log.md"


def test_the_decision_log_append_refuses_a_link_and_writes_nothing_outside(feature_pkg, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "elsewhere.md"
    outside.write_text("someone else's file\n", encoding="utf-8")
    log = _decision_log(feature_pkg)
    log.unlink()
    log.symlink_to(outside)
    with pytest.raises(GuardError) as err:
        screening.record(feature_pkg, "export-csv", "security-engineer", "clear", "a note")
    assert "the decision log of package export-csv" in str(err.value)
    assert "mw package status export-csv" in str(err.value)
    assert outside.read_text(encoding="utf-8") == "someone else's file\n"
    assert package.load(feature_pkg, "export-csv").screening["security-engineer"] == "pending"


def test_the_decision_log_append_refuses_a_fifo(feature_pkg):
    import os
    log = _decision_log(feature_pkg)
    log.unlink()
    if not hasattr(os, "mkfifo"):
        pytest.skip("no named pipes on this platform")
    os.mkfifo(str(log))
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "security-engineer", "clear", "a note")


def test_the_decision_log_append_keeps_its_form_and_a_long_log(feature_pkg):
    log = _decision_log(feature_pkg)
    old = "# Decision log\n\n" + ("an ordinary line of a long log\n" * 70000)
    assert len(old.encode("utf-8")) > 2 * 1024 * 1024
    log.write_text(old.rstrip("\n"), encoding="utf-8")
    screening.append_log(feature_pkg, "export-csv", "Screening — an entry\n\n")
    assert log.read_text(encoding="utf-8") == old + "\nScreening — an entry\n"


def test_the_decision_log_append_starts_a_missing_log(feature_pkg):
    log = _decision_log(feature_pkg)
    log.unlink()
    screening.append_log(feature_pkg, "export-csv", "an entry")
    assert log.read_text(encoding="utf-8") == "\nan entry\n"


def test_an_unreadable_log_is_not_replaced(feature_pkg, monkeypatch):
    log = _decision_log(feature_pkg)
    before = log.read_bytes()

    def unreadable(root, path, limit=0):
        raise project.Unreadable("missing")

    monkeypatch.setattr(project, "read_bounded", unreadable)
    with pytest.raises(GuardError):
        screening.append_log(feature_pkg, "export-csv", "an entry")
    assert log.read_bytes() == before
