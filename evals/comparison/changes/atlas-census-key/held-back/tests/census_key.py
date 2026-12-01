"""Shared by the held-back tests for atlas-census-key. Uses only what the starting commit has."""
import json
from collections.abc import Callable
from pathlib import Path

import httpx
from pnw_health.config import Paths
from pnw_health.fetch import make_client
from pnw_health.indicators import load_catalog
from pnw_health.sources.acs import acs_cache_path
from tests.helpers import make_boundary_zip

FIXTURES = Path("tests/fixtures")  # the tests run from pipeline/
ACS_SAMPLE = FIXTURES / "acs_profile_2024_sample.json"


def serving(tmp_path: Path, seen: list[str]) -> httpx.Client:
    """A client that answers every source from the project's recorded samples, and notes each host."""
    _, *rows = json.loads(ACS_SAMPLE.read_text())
    fips = [r[-2] + r[-1] for r in rows if r[-2] in {"53", "41", "16", "02"}]
    boundary = make_boundary_zip(tmp_path / "zip" / "b.zip", [*fips, "06037"])

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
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


def refusing(seen: list[str]) -> httpx.Client:
    """A client that notes each request and fails it: nothing should be downloaded."""
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        return httpx.Response(500, text="network should not be used")

    return make_client(httpx.MockTransport(handler))


def cache_acs(paths: Paths) -> None:
    """Put the ACS data where an earlier run would have left it."""
    dest = acs_cache_path(paths.raw, load_catalog())
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(ACS_SAMPLE.read_bytes())


Handler = Callable[[httpx.Request], httpx.Response]
