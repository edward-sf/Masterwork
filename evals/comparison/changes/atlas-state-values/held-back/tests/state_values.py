"""Shared by the held-back tests for atlas-state-values.

The tests run the pipeline's export stage, the way its command does, on data with a state's values
taken out. They never call the validation function itself: a build is free to change it.
Everything used here is in the starting commit, apart from PARTIAL_STATES, which the request names.
"""
import json
from pathlib import Path

import httpx
import pandas as pd
from pnw_health.cli import Stage, StageInputError, run_pipeline
from pnw_health.config import Paths
from pnw_health.fetch import make_client
from pnw_health.validate import DataValidationError
from tests.helpers import make_boundary_zip

FIXTURES = Path("tests/fixtures")  # the tests run from pipeline/
ACS_SAMPLE = FIXTURES / "acs_profile_2024_sample.json"
STATES = {"AK": "02", "ID": "16", "OR": "41", "WA": "53"}


def _serving(tmp_path: Path) -> httpx.Client:
    _, *rows = json.loads(ACS_SAMPLE.read_text())
    fips = [r[-2] + r[-1] for r in rows if r[-2] in set(STATES.values())]
    boundary = make_boundary_zip(tmp_path / "zip" / "b.zip", [*fips, "06037"])

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.census.gov":
            return httpx.Response(200, content=ACS_SAMPLE.read_bytes())
        if request.url.host == "data.cdc.gov":
            return httpx.Response(200, content=(FIXTURES / "places_2025_sample.json").read_bytes())
        if request.url.host == "www.countyhealthrankings.org":
            name = "chr_2023_sample.csv" if request.url.path.endswith("2023_0.csv") else "chr_2025_sample.csv"
            return httpx.Response(200, content=(FIXTURES / name).read_bytes())
        if request.url.path.endswith("cb_2024_us_county_5m.zip"):
            return httpx.Response(200, content=boundary.read_bytes())
        return httpx.Response(404)

    return make_client(httpx.MockTransport(handler))


def harmonized(tmp_path: Path) -> Paths:
    """A fresh repository folder with the sample data fetched and harmonized, ready to export."""
    paths = Paths.default(tmp_path / "repo")
    with _serving(tmp_path) as client:
        run_pipeline(paths, Stage.fetch, client=client, api_key="K")
        run_pipeline(paths, Stage.harmonize, client=client)
    return paths


def values(paths: Paths) -> pd.DataFrame:
    return pd.read_parquet(paths.interim / "long.parquet")


def in_state(frame: pd.DataFrame, indicator: str, state: str) -> pd.Series:
    return (frame.indicator_id == indicator) & frame.fips.str.startswith(STATES[state])


def two_indicators(paths: Paths) -> tuple[str, str]:
    """Two indicators that each have a value in at least two counties of every state."""
    frame = values(paths)
    found = [
        indicator for indicator in sorted(frame.indicator_id.unique())
        if all(frame[in_state(frame, indicator, state)].value.notna().sum() >= 2 for state in STATES)
    ]
    assert len(found) >= 2, "the sample data has too few complete indicators for these tests"
    return found[0], found[1]


def save(paths: Paths, frame: pd.DataFrame) -> None:
    frame.to_parquet(paths.interim / "long.parquet")


def problems(tmp_path: Path, paths: Paths) -> list[str]:
    """The validation problems the export stage reports, or none.

    The export validates first. On changed data it then stops for want of a matching model, which
    is not a validation problem and is not what these tests are about.
    """
    try:
        with _serving(tmp_path) as client:
            run_pipeline(paths, Stage.export, client=client)
    except DataValidationError as err:
        return list(err.problems)
    except StageInputError:
        return []
    return []


def no_values(problems_found: list[str]) -> list[str]:
    return [p for p in problems_found if "no values for" in p]
