"""Held-back acceptance tests: the four export files change as a set."""
import json
from pathlib import Path

import pytest
from export_set import FOUR, broken, export_args, write
from pnw_health.export import write_exports


def files(out: Path) -> dict[str, bytes]:
    return {name: (out / name).read_bytes() for name in FOUR}


def test_a_first_export_writes_the_four_files(tmp_path: Path) -> None:
    out = tmp_path / "data"
    write(write_exports, out, export_args())
    assert sorted(p.name for p in out.iterdir()) == FOUR


def test_a_good_export_replaces_all_four(tmp_path: Path) -> None:
    out = tmp_path / "data"
    write(write_exports, out, export_args())
    before = files(out)
    write(write_exports, out, export_args(version="9.9.9", value=2.0))
    after = files(out)
    assert all(after[name] != before[name] for name in FOUR)
    assert json.loads(after["manifest.json"])["schema_version"] == "9.9.9"


@pytest.mark.parametrize("failing", ["values", "topology", "model"])
def test_a_failed_export_leaves_the_last_export_as_it_was(tmp_path: Path, failing: str) -> None:
    out = tmp_path / "data"
    write(write_exports, out, export_args())
    before = files(out)
    args = export_args(version="9.9.9", value=2.0)
    args[failing] = broken(args[failing])
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        write(write_exports, out, args)
    assert files(out) == before
