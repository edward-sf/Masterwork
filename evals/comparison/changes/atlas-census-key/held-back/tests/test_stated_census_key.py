"""Held-back acceptance tests: a missing Census key stops the run before anything is downloaded."""
from pathlib import Path

import pytest
from census_key import cache_acs, refusing, serving
from pnw_health import cli
from pnw_health.cli import Stage, StageInputError, run_pipeline
from pnw_health.config import Paths
from typer.testing import CliRunner


def test_no_key_and_nothing_downloaded_yet_fails_before_any_request(tmp_path: Path) -> None:
    seen: list[str] = []
    with refusing(seen) as client, pytest.raises(StageInputError) as err:
        run_pipeline(Paths.default(tmp_path / "repo"), Stage.fetch, client=client, api_key=None)
    assert "CENSUS_API_KEY" in str(err.value)
    assert seen == []


def test_an_empty_key_is_no_key(tmp_path: Path) -> None:
    seen: list[str] = []
    with refusing(seen) as client, pytest.raises(StageInputError):
        run_pipeline(Paths.default(tmp_path / "repo"), Stage.fetch, client=client, api_key="")
    assert seen == []


def test_a_refresh_without_the_key_fails_before_any_request(tmp_path: Path) -> None:
    paths = Paths.default(tmp_path / "repo")
    cache_acs(paths)
    seen: list[str] = []
    with refusing(seen) as client, pytest.raises(StageInputError) as err:
        run_pipeline(paths, Stage.fetch, client=client, api_key=None, refresh=True)
    assert "CENSUS_API_KEY" in str(err.value)
    assert seen == []


def test_the_command_says_the_key_is_not_set_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CENSUS_API_KEY", "")
    seen: list[str] = []
    monkeypatch.setattr(cli, "make_client", lambda: refusing(seen))
    result = CliRunner().invoke(cli.app, ["run", "--stage", "fetch", "--root", str(tmp_path)])
    assert result.exit_code == 1
    assert "CENSUS_API_KEY" in result.output
    assert seen == []


def test_with_the_key_everything_is_downloaded_as_before(tmp_path: Path) -> None:
    seen: list[str] = []
    with serving(tmp_path, seen) as client:
        run_pipeline(Paths.default(tmp_path / "repo"), Stage.fetch, client=client, api_key="K")
    assert "api.census.gov" in seen
