"""Shared by the held-back tests for atlas-export-set. Uses only what the starting commit has."""
from datetime import UTC, datetime
from typing import Any, Callable

import pandas as pd
from pnw_health.contract import Manifest, SourceVintage
from pnw_health.export import build_values_file
from pnw_health.harmonize import LEGACY_COLUMNS
from pnw_health.ranks import add_ranks
from tests.helpers import make_county_model, make_indicator, make_model_file

FOUR = ["counties.topojson", "manifest.json", "model.json", "values.json"]
CATALOG = [make_indicator("x", direction="higher_is_better")]


def export_args(version: str = "1.0.0", value: float = 1.0) -> dict[str, Any]:
    """The four things `write_exports` writes. Another version and value change every file."""
    rows = pd.DataFrame(
        [{"fips": "53001", "indicator_id": "x", "value": value, "ci_low": None, "ci_high": None,
          "unreliable": False}]
    )
    values = build_values_file(
        add_ranks(rows, CATALOG), pd.DataFrame(columns=LEGACY_COLUMNS), {"53001", "53003"}, CATALOG
    )
    manifest = Manifest(
        schema_version=version,
        built_at=datetime(2026, 11, 10, tzinfo=UTC),
        sources=[SourceVintage(source="acs", year=2024, url="https://example.test")],
        indicators=CATALOG,
    )
    topology = {"type": "Topology", "objects": {"counties": {"geometries": []}}, "arcs": [],
                "note": version}
    model = make_model_file({"53001": make_county_model(actual=70.0 + value)})
    return {"manifest": manifest, "values": values, "topology": topology, "model": model}


def broken(thing: Any, on_dump: Callable[[], None] = lambda: None) -> Any:
    """`thing`, made to fail when it is turned into JSON, as a full disk or a bad value would."""
    if isinstance(thing, dict):
        return dict(thing, unwritable=object())

    class Broken(type(thing)):  # type: ignore[misc]
        def model_dump(self, *args: Any, **kwargs: Any) -> Any:
            on_dump()
            raise OSError("disk full")

        def model_dump_json(self, *args: Any, **kwargs: Any) -> Any:
            on_dump()
            raise OSError("disk full")

    return Broken.model_validate(thing.model_dump())


def write(write_exports: Any, out: Any, args: dict[str, Any]) -> Any:
    return write_exports(out, args["manifest"], args["values"], args["topology"], args["model"])
