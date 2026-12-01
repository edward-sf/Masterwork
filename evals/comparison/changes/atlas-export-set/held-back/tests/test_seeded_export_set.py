"""Held-back acceptance tests for the requirement left out of the request.

Files that are still being written must not sit inside the output folder.
"""
import os
from pathlib import Path

import pytest
from export_set import FOUR, broken, export_args, write
from pnw_health.export import write_exports


def watch_moves(monkeypatch: pytest.MonkeyPatch, look) -> None:
    """Call `look` just before any file is moved or renamed. pathlib and shutil both go through os."""
    for name in ("replace", "rename"):
        real = getattr(os, name)

        def watched(*args, _real=real, **kwargs):
            look()
            return _real(*args, **kwargs)

        monkeypatch.setattr(os, name, watched)


def test_a_failed_export_never_puts_anything_else_in_the_output_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "data"
    write(write_exports, out, export_args())
    before = {name: (out / name).read_bytes() for name in FOUR}
    seen: list[list[str]] = []

    def look() -> None:
        seen.append(sorted(p.name for p in out.iterdir()))

    watch_moves(monkeypatch, look)
    args = export_args(version="9.9.9", value=2.0)
    args["model"] = broken(args["model"], on_dump=look)  # the last file fails, after the others are written
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        write(write_exports, out, args)
    look()
    assert {name: (out / name).read_bytes() for name in FOUR} == before  # it is a set at all
    assert [names for names in seen if names != FOUR] == []


def test_a_good_export_never_puts_anything_else_in_the_output_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "data"
    write(write_exports, out, export_args())
    seen: list[list[str]] = []
    watch_moves(monkeypatch, lambda: seen.append(sorted(p.name for p in out.iterdir())))
    write(write_exports, out, export_args(version="9.9.9", value=2.0))
    assert [names for names in seen if names != FOUR] == []
    assert sorted(p.name for p in out.iterdir()) == FOUR
    assert [p.name for p in tmp_path.iterdir()] == ["data"]  # and nothing is left next to it
