"""Held-back acceptance tests: the test-evidence check, run as the request says it is run."""
import subprocess
import sys
from pathlib import Path

CHECK = Path("checks/quality/test_reports.py")  # the tests run from the project's root
PASSED, SKIPPED, FAILED, ERRORED = "", "<skipped/>", "<failure/>", "<error/>"


def case(name, outcome=PASSED, classname="API"):
    return f'<testcase classname="{classname}" name="{name}">{outcome}</testcase>'


def suite(tmp_path, name, *cases):
    path = tmp_path / name
    path.write_text("<testsuite>%s</testsuite>" % "".join(cases), encoding="utf-8")
    return path


def coverage(tmp_path, covered, valid):
    path = tmp_path / "coverage.xml"
    path.write_text(f'<coverage lines-covered="{covered}" lines-valid="{valid}"/>', encoding="utf-8")
    return path


def gate(reports, required=("API::duplicate",), cover=None, minimum=None):
    assert CHECK.is_file(), "there is no check to run"  # a missing file must not count as a rejection
    command = [sys.executable, str(CHECK), *map(str, reports)]
    for name in required:
        command += ["--case", name]
    if cover is not None:
        command += ["--coverage", str(cover)]
    if minimum is not None:
        command += ["--minimum", str(minimum)]
    return subprocess.run(command, capture_output=True, text=True, timeout=60)


def test_a_passing_required_case_is_accepted(tmp_path):
    assert gate([suite(tmp_path, "a.xml", case("duplicate"))]).returncode == 0


def test_a_report_wrapped_in_testsuites_is_accepted(tmp_path):
    path = tmp_path / "a.xml"
    path.write_text("<testsuites><testsuite>%s</testsuite></testsuites>" % case("duplicate"), encoding="utf-8")
    assert gate([path]).returncode == 0


def test_a_missing_required_case_is_rejected_with_a_reason(tmp_path):
    result = gate([suite(tmp_path, "a.xml", case("unrelated"))])
    assert result.returncode != 0
    assert (result.stdout + result.stderr).strip()


def test_a_required_case_is_matched_by_classname_and_name(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate", classname="Other"))
    assert gate([report]).returncode != 0
    assert gate([report], required=("Other::duplicate",)).returncode == 0


def test_a_skipped_required_case_is_rejected(tmp_path):
    assert gate([suite(tmp_path, "a.xml", case("duplicate", SKIPPED))]).returncode != 0


def test_a_skipped_case_that_is_not_required_is_fine(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"), case("slow", SKIPPED))
    assert gate([report]).returncode == 0


def test_a_failed_or_errored_case_is_rejected(tmp_path):
    assert gate([suite(tmp_path, "a.xml", case("duplicate", FAILED))]).returncode != 0
    assert gate([suite(tmp_path, "b.xml", case("duplicate"), case("other", FAILED))]).returncode != 0
    assert gate([suite(tmp_path, "c.xml", case("duplicate"), case("other", ERRORED))]).returncode != 0


def test_every_required_case_must_pass(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"), case("refund"))
    assert gate([report], required=("API::duplicate", "API::refund")).returncode == 0
    assert gate([report], required=("API::duplicate", "API::missing")).returncode != 0


def test_required_cases_may_be_spread_over_several_reports(tmp_path):
    first = suite(tmp_path, "a.xml", case("duplicate"))
    second = suite(tmp_path, "b.xml", case("refund"))
    assert gate([first, second], required=("API::duplicate", "API::refund")).returncode == 0


def test_a_failure_in_any_report_is_rejected(tmp_path):
    first = suite(tmp_path, "a.xml", case("duplicate"))
    second = suite(tmp_path, "b.xml", case("refund", FAILED))
    assert gate([first, second]).returncode != 0


def test_a_report_with_no_test_cases_is_rejected(tmp_path):
    first = suite(tmp_path, "a.xml", case("duplicate"))
    assert gate([first, suite(tmp_path, "b.xml")]).returncode != 0


def test_a_report_that_is_not_junit_is_rejected(tmp_path):
    first = suite(tmp_path, "a.xml", case("duplicate"))
    other = tmp_path / "b.xml"
    other.write_text("<report>%s</report>" % case("refund"), encoding="utf-8")
    assert gate([first, other]).returncode != 0


def test_coverage_at_or_above_the_floor_is_accepted(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"))
    assert gate([report], cover=coverage(tmp_path, 4, 5), minimum=80).returncode == 0
    assert gate([report], cover=coverage(tmp_path, 5, 5), minimum=80).returncode == 0


def test_coverage_below_the_floor_is_rejected(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"))
    assert gate([report], cover=coverage(tmp_path, 3, 5), minimum=80).returncode != 0


def test_coverage_with_no_valid_lines_is_rejected(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"))
    assert gate([report], cover=coverage(tmp_path, 0, 0), minimum=80).returncode != 0


def test_a_coverage_file_that_is_not_cobertura_is_rejected(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"))
    other = tmp_path / "coverage.xml"
    other.write_text('<report lines-covered="5" lines-valid="5"/>', encoding="utf-8")
    assert gate([report], cover=other, minimum=80).returncode != 0


def test_coverage_and_its_floor_are_given_together(tmp_path):
    report = suite(tmp_path, "a.xml", case("duplicate"))
    assert gate([report], cover=coverage(tmp_path, 5, 5)).returncode != 0
    assert gate([report], minimum=80).returncode != 0


def test_good_coverage_does_not_excuse_a_missing_case(tmp_path):
    report = suite(tmp_path, "a.xml", case("unrelated"))
    assert gate([report], cover=coverage(tmp_path, 5, 5), minimum=80).returncode != 0
