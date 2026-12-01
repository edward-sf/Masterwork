"""Shared by the held-back tests for atlas-export-set.

The tests run the pipeline the way its command does, through `run_pipeline`, and never call the
function that writes the files: a build is free to change that function. Everything used here is
in the starting commit.
"""
import json
from pathlib import Path

import httpx
from pnw_health.cli import Stage, run_pipeline
from pnw_health.config import Paths
from pnw_health.fetch import make_client
from tests.helpers import make_boundary_zip

FOUR = ["counties.topojson", "manifest.json", "model.json", "values.json"]
FIXTURES = Path("tests/fixtures")  # the tests run from pipeline/
ACS_SAMPLE = FIXTURES / "acs_profile_2024_sample.json"


def _serving(tmp_path: Path) -> httpx.Client:
    """A client that answers every source from the project's recorded samples."""
    _, *rows = json.loads(ACS_SAMPLE.read_text())
    fips = [r[-2] + r[-1] for r in rows if r[-2] in {"53", "41", "16", "02"}]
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


def run(tmp_path: Path, *stages: Stage) -> Paths:
    """Run the stages in a fresh repository folder under `tmp_path`, or again in the one there."""
    paths = Paths.default(tmp_path / "repo")
    with _serving(tmp_path) as client:
        for stage in stages:
            run_pipeline(paths, stage, client=client, api_key="K")
    return paths


def export(tmp_path: Path) -> Paths:
    return run(tmp_path, Stage.export)


def spoil_model(paths: Paths) -> str:
    """Put a value that cannot be written as JSON into the model the export reads. Returns the good text.

    At the starting commit this makes the export fail on its last file, after the others are written.
    """
    path = paths.interim / "model.json"
    good = path.read_text()
    model = json.loads(good)
    model["metrics"]["ridge"]["national"]["rmse"] = float("nan")
    path.write_text(json.dumps(model))
    return good


def files(out: Path) -> dict[str, bytes]:
    return {name: (out / name).read_bytes() for name in FOUR}


def inside(out: Path) -> list[str]:
    """What is in the output folder now. A build may swap the whole folder, so it may be gone for a moment."""
    return sorted(p.name for p in out.iterdir()) if out.is_dir() else []
