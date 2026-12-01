"""Held-back acceptance tests: the four export files change as a set."""
import json
from pathlib import Path

import pytest
from export_set import FOUR, export, files, inside, run, spoil_model
from pnw_health.cli import Stage


def test_a_full_run_writes_the_four_files(tmp_path: Path) -> None:
    paths = run(tmp_path, Stage.all)
    assert inside(paths.out) == FOUR


def test_a_second_export_replaces_the_set(tmp_path: Path) -> None:
    paths = run(tmp_path, Stage.all)
    before = files(paths.out)
    export(tmp_path)
    after = files(paths.out)
    assert inside(paths.out) == FOUR
    assert after["manifest.json"] != before["manifest.json"]  # it carries the time it was built
    assert json.loads(after["manifest.json"])["indicators"] == json.loads(before["manifest.json"])["indicators"]


def test_a_failed_export_leaves_the_last_export_as_it_was(tmp_path: Path) -> None:
    paths = run(tmp_path, Stage.all)
    before = files(paths.out)
    spoil_model(paths)
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        export(tmp_path)
    assert files(paths.out) == before


def test_a_failed_first_export_leaves_none_of_the_four_files(tmp_path: Path) -> None:
    paths = run(tmp_path, Stage.fetch, Stage.harmonize, Stage.model)
    spoil_model(paths)
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        export(tmp_path)
    assert [name for name in FOUR if (paths.out / name).exists()] == []


def test_an_export_after_a_failed_one_works(tmp_path: Path) -> None:
    paths = run(tmp_path, Stage.all)
    before = files(paths.out)
    good = spoil_model(paths)
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        export(tmp_path)
    (paths.interim / "model.json").write_text(good)
    export(tmp_path)
    assert inside(paths.out) == FOUR
    assert files(paths.out)["manifest.json"] != before["manifest.json"]
