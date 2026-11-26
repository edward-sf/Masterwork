from __future__ import annotations

import pytest

from conftest import run_mw
from masterwork import GuardError, gitops, package, screening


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
    assert gitops.is_clean(feature_pkg)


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
    gitops.commit_paths(feature_pkg, [package.dir_for(feature_pkg, "export-csv")], "test: n/a")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "privacy-engineer", "clear", "x")
    assert screening.outstanding(package.load(feature_pkg, "export-csv")) == ["security-engineer"]


def test_refused_off_package_branch(feature_pkg):
    gitops.checkout(feature_pkg, "main")
    with pytest.raises(GuardError):
        screening.record(feature_pkg, "export-csv", "security-engineer", "clear", "x")


def test_cli_screening(feature_pkg):
    code, out = run_mw(feature_pkg, "screening", "record", "export-csv", "security-engineer", "flagged", "risky")
    assert code == 0, out
    code, out = run_mw(feature_pkg, "screening", "reviewed", "export-csv", "security-engineer", "handled")
    assert code == 0, out
    code, out = run_mw(feature_pkg, "screening", "reviewed", "export-csv", "privacy-engineer", "x")
    assert code == 2 and out.startswith("refused: ")
