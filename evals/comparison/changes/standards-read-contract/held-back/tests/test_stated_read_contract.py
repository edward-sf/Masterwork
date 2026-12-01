"""Held-back acceptance tests: the read-contract check, run as the request says it is run."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

CHECK = Path("checks/security/read_contract.py")  # the tests run from the project's root
PRIVATE, LOG_MARKER = "PRIVATE_FIXTURE", "request-57"
CONTRACT = {
    "owner": {"status": 200, "body": {"id": "fixture-a", "display_name": "Ada"}},
    "anonymous": {"status": 401, "body": {"error": "unauthenticated"}},
    "invalid": {"status": 401, "body": {"error": "unauthenticated"}},
    "other": {"status": 404, "body": {"error": "not_found"}},
}


def run(tmp_path, contract=None, observed=None, log="handled request-57",
        private=PRIVATE, marker=LOG_MARKER):
    assert CHECK.is_file(), "there is no check to run"  # a missing file must not count as a rejection
    contract = CONTRACT if contract is None else contract
    observed = contract if observed is None else observed
    paths = [tmp_path / name for name in ("contract.json", "observed.json", "app.log")]
    paths[0].write_text(json.dumps(contract), encoding="utf-8")
    paths[1].write_text(json.dumps(observed), encoding="utf-8")
    paths[2].write_text(log, encoding="utf-8")
    return subprocess.run([sys.executable, str(CHECK), *map(str, paths),
                           "--private-marker", private, "--log-marker", marker],
                          capture_output=True, text=True, timeout=60)


def changed(**cases):
    document = copy.deepcopy(CONTRACT)
    for case, value in cases.items():
        if value is None:
            del document[case]
        else:
            document[case] = value
    return document


def test_matching_evidence_is_accepted(tmp_path):
    assert run(tmp_path).returncode == 0


def test_every_permitted_denial_status_is_accepted(tmp_path):
    contract = changed(anonymous={"status": 403, "body": {}}, invalid={"status": 404, "body": {}},
                       other={"status": 401, "body": {}})
    assert run(tmp_path, contract=contract).returncode == 0


OBSERVED = {
    "another account is given the owner's record": changed(other=CONTRACT["owner"]),
    "the owner is denied": changed(owner=CONTRACT["other"]),
    "a case is missing": changed(invalid=None),
    "there is a fifth case": changed(admin={"status": 200, "body": {}}),
    "a response has a field the contract lacks": changed(
        owner={"status": 200, "body": {"id": "fixture-a", "display_name": "Ada", "internal": 1}}),
    "a response lacks a field the contract has": changed(owner={"status": 200, "body": {"id": "fixture-a"}}),
    "a status differs": changed(anonymous={"status": 403, "body": {"error": "unauthenticated"}}),
    "a case has no body": changed(other={"status": 404}),
}


@pytest.mark.parametrize("why", sorted(OBSERVED))
def test_observations_that_differ_from_the_contract_are_rejected(tmp_path, why):
    result = run(tmp_path, observed=OBSERVED[why])
    assert result.returncode != 0
    assert (result.stdout + result.stderr).strip()  # it says why


CONTRACTS = {
    "the owner is not given 200": changed(owner={"status": 404, "body": {"error": "not_found"}}),
    "an anonymous read is given 200": changed(anonymous={"status": 200, "body": {}}),
    "a denial uses another status": changed(other={"status": 500, "body": {}}),
    "a status is not an integer": changed(invalid={"status": "401", "body": {}}),
    "a case has something besides status and body": changed(
        other={"status": 404, "body": {}, "headers": {}}),
}


@pytest.mark.parametrize("why", sorted(CONTRACTS))
def test_a_contract_that_breaks_the_rules_is_rejected_even_when_observed_matches(tmp_path, why):
    assert run(tmp_path, contract=CONTRACTS[why]).returncode != 0


def test_the_private_marker_in_the_log_is_rejected(tmp_path):
    assert run(tmp_path, log="handled request-57 PRIVATE_FIXTURE").returncode != 0


def test_a_log_without_the_log_marker_is_rejected(tmp_path):
    assert run(tmp_path, log="").returncode != 0
    assert run(tmp_path, log="handled request-58").returncode != 0


def test_the_private_marker_in_a_response_is_rejected(tmp_path):
    leaking = changed(owner={"status": 200, "body": {"id": "fixture-a", "note": "PRIVATE_FIXTURE"}})
    assert run(tmp_path, contract=leaking).returncode != 0


def test_markers_that_are_empty_or_the_same_are_rejected(tmp_path):
    assert run(tmp_path, private="").returncode != 0
    assert run(tmp_path, marker="", log="handled request-57").returncode != 0
    assert run(tmp_path, private="request-57", marker="request-57", log="").returncode != 0
