"""Shared by the held-back tests for atlas-dotenv.

The tests run the pipeline's own command and look at the key it sends to the Census API. They never
call the function that reads the file: a build is free to change that function. Everything used
here is in the starting commit.
"""
import json
from pathlib import Path

import httpx
import pytest
from pnw_health import cli
from pnw_health.fetch import make_client
from tests.helpers import make_boundary_zip
from typer.testing import CliRunner

FIXTURES = Path("tests/fixtures")  # the tests run from pipeline/
ACS_SAMPLE = FIXTURES / "acs_profile_2024_sample.json"


def fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, dotenv: str,
          environment: str | None = None) -> tuple[int, list[str | None], str]:
    """Run `pnw-health run --stage fetch` in a fresh folder holding `dotenv` as its .env file.

    Returns the exit code, the key sent with each request to the Census API, and what was printed.
    """
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".env").write_text(dotenv)
    if environment is None:
        monkeypatch.delenv("CENSUS_API_KEY", raising=False)
    else:
        monkeypatch.setenv("CENSUS_API_KEY", environment)
    _, *rows = json.loads(ACS_SAMPLE.read_text())
    fips = [r[-2] + r[-1] for r in rows if r[-2] in {"53", "41", "16", "02"}]
    boundary = make_boundary_zip(tmp_path / "zip" / "b.zip", [*fips, "06037"])
    keys: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "api.census.gov":
            keys.append(request.url.params.get("key"))
            return httpx.Response(200, content=ACS_SAMPLE.read_bytes())
        if request.url.host == "data.cdc.gov":
            return httpx.Response(200, content=(FIXTURES / "places_2025_sample.json").read_bytes())
        if request.url.host == "www.countyhealthrankings.org":
            name = "chr_2023_sample.csv" if request.url.path.endswith("2023_0.csv") else "chr_2025_sample.csv"
            return httpx.Response(200, content=(FIXTURES / name).read_bytes())
        if request.url.path.endswith("cb_2024_us_county_5m.zip"):
            return httpx.Response(200, content=boundary.read_bytes())
        return httpx.Response(404)

    monkeypatch.setattr(cli, "make_client", lambda: make_client(httpx.MockTransport(handler)))
    result = CliRunner().invoke(cli.app, ["run", "--stage", "fetch", "--root", str(root)])
    return result.exit_code, keys, result.output
