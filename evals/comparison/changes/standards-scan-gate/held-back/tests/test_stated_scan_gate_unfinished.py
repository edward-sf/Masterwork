"""Held-back acceptance tests for a requirement the request states.

It was left out of the request at first. Nothing is left out of this change now.

A report that does not show the scan ran to the end is rejected. Each test first checks that a
finished, clean scan is accepted, so a check that rejects everything cannot pass.
"""
import pytest
from scan_reports import TOOLS, clean, gate

TOOL = TOOLS[0]


def without(run, key):
    return {k: v for k, v in run.items() if k != key}


UNFINISHED = {
    "no runs": [],
    "a run with no list of results": [without(clean(TOOL), "results")],
    "a run with no record of the scanner running": [without(clean(TOOL), "invocations")],
    "a run with an empty record of the scanner running": [dict(clean(TOOL), invocations=[])],
    "a run whose scanner did not finish": [dict(clean(TOOL), invocations=[{"executionSuccessful": False}])],
    "one finished invocation beside one that failed": [
        dict(clean(TOOL), invocations=[{"executionSuccessful": True}, {"executionSuccessful": False}])],
    "results kept in an external file": [
        dict(clean(TOOL), externalPropertyFileReferences={"results": [{"location": {"uri": "r.json"}}]})],
}


@pytest.mark.parametrize("why", sorted(UNFINISHED))
def test_a_scan_that_did_not_run_to_the_end_is_rejected(tmp_path, why):
    assert gate(tmp_path, [clean(TOOL)], TOOL).returncode == 0
    assert gate(tmp_path, UNFINISHED[why], TOOL).returncode != 0
