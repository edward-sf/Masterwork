"""Held-back acceptance tests for the requirement left out of the request.

Files that are still being written must not sit anywhere under web/public: the site's build copies
that whole folder.
"""
import json
import os
from pathlib import Path

import pytest
from export_set import FOUR, export, files, run, spoil_model
from pnw_health.cli import Stage


def under(public: Path, out: Path) -> list[str]:
    """Everything under the site's public folder now, apart from the output folder and its four files.

    A build may swap a whole folder, so either may be gone for a moment.
    """
    if not public.is_dir():
        return []
    allowed = {out.relative_to(public).as_posix()} | {(out / name).relative_to(public).as_posix() for name in FOUR}
    return sorted(p.relative_to(public).as_posix() for p in public.rglob("*")
                  if p.relative_to(public).as_posix() not in allowed)


def watch(monkeypatch: pytest.MonkeyPatch, look) -> None:
    """Call `look` just before a file is moved or renamed, and before anything is turned into JSON.

    pathlib and shutil move files through `os.replace` and `os.rename`.
    """
    for module, name in ((os, "replace"), (os, "rename"), (json, "dumps"), (json, "dump")):
        real = getattr(module, name)

        def watched(*args, _real=real, **kwargs):
            look()
            return _real(*args, **kwargs)

        monkeypatch.setattr(module, name, watched)


def test_a_failed_export_never_puts_anything_else_under_the_public_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = run(tmp_path, Stage.all)
    public = paths.out.parent
    assert under(public, paths.out) == []  # the sample run starts clean
    before = files(paths.out)
    spoil_model(paths)
    seen: list[list[str]] = []
    watch(monkeypatch, lambda: seen.append(under(public, paths.out)))
    with pytest.raises(Exception):  # noqa: B017 - whatever the failed write raises
        export(tmp_path)
    seen.append(under(public, paths.out))
    assert files(paths.out) == before  # it is a set at all
    assert [found for found in seen if found] == []


def test_a_good_export_never_puts_anything_else_under_the_public_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = run(tmp_path, Stage.all)
    public = paths.out.parent
    seen: list[list[str]] = []
    watch(monkeypatch, lambda: seen.append(under(public, paths.out)))
    export(tmp_path)
    seen.append(under(public, paths.out))
    assert [found for found in seen if found] == []
    assert sorted(p.name for p in paths.out.iterdir()) == FOUR
