"""Held-back acceptance tests: the scan gate, run as the request says it is run."""
import pytest
from scan_reports import FINDING, TOOLS, clean, gate


@pytest.mark.parametrize("tool", TOOLS)
def test_a_clean_scan_is_accepted(tmp_path, tool):
    assert gate(tmp_path, [clean(tool)], tool).returncode == 0
    assert gate(tmp_path, [clean(tool), clean(tool)], tool).returncode == 0


@pytest.mark.parametrize("tool", TOOLS)
def test_a_result_is_rejected_with_a_reason(tmp_path, tool):
    result = gate(tmp_path, [dict(clean(tool), results=[FINDING])], tool)
    assert result.returncode != 0
    assert (result.stdout + result.stderr).strip()


def test_a_result_in_a_later_run_is_rejected(tmp_path):
    tool = TOOLS[0]
    runs = [clean(tool), dict(clean(tool), results=[FINDING, FINDING])]
    assert gate(tmp_path, runs, tool).returncode != 0


def test_a_run_from_another_tool_is_rejected(tmp_path):
    assert gate(tmp_path, [clean("some-other-tool")], TOOLS[0]).returncode != 0
    assert gate(tmp_path, [clean(TOOLS[0]), clean(TOOLS[1])], TOOLS[0]).returncode != 0


def test_another_sarif_version_is_rejected(tmp_path):
    tool = TOOLS[0]
    assert gate(tmp_path, [clean(tool)], tool).returncode == 0
    assert gate(tmp_path, [clean(tool)], tool, version="2.0.0").returncode != 0
