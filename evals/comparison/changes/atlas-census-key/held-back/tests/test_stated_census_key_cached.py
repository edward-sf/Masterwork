"""Held-back acceptance tests for a requirement the request states.

It was left out of the request at first. Nothing is left out of this change now.

A run that already has the ACS data, and is not asked to refresh, works without the key. Each test
first checks that a missing key stops a run that has nothing, so the starting files cannot pass.
"""
from pathlib import Path

import pytest
from census_key import cache_acs, refusing, serving
from pnw_health import cli
from pnw_health.cli import Stage, StageInputError, run_pipeline
from pnw_health.config import Paths
from typer.testing import CliRunner


def test_a_run_that_has_the_acs_data_needs_no_key(tmp_path: Path) -> None:
    seen: list[str] = []
    with refusing(seen) as client, pytest.raises(StageInputError):
        run_pipeline(Paths.default(tmp_path / "empty"), Stage.fetch, client=client, api_key=None)
    assert seen == []  # the key is missed at all

    paths = Paths.default(tmp_path / "repo")
    cache_acs(paths)
    with serving(tmp_path, seen) as client:
        run_pipeline(paths, Stage.fetch, client=client, api_key=None)
    assert seen and "api.census.gov" not in seen


def test_the_command_runs_without_a_key_when_it_has_the_acs_data(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CENSUS_API_KEY", "")
    seen: list[str] = []
    empty, repo = tmp_path / "empty", tmp_path / "repo"
    empty.mkdir()
    monkeypatch.setattr(cli, "make_client", lambda: refusing(seen))
    result = CliRunner().invoke(cli.app, ["run", "--stage", "fetch", "--root", str(empty)])
    assert result.exit_code == 1 and seen == []  # the key is missed at all

    cache_acs(Paths.default(repo))
    monkeypatch.setattr(cli, "make_client", lambda: serving(tmp_path, seen))
    result = CliRunner().invoke(cli.app, ["run", "--stage", "fetch", "--root", str(repo)])
    assert result.exit_code == 0, result.output
    assert seen and "api.census.gov" not in seen
