from __future__ import annotations

from pathlib import Path

import pytest
from conftest import run_mw

from masterwork import MasterworkError, canon
from masterwork.canon import load_index, save_index
from masterwork.project import paths

TEMPLATE_INDEX = Path(__file__).resolve().parents[1] / "plugin" / "templates" / "canon" / "index.md"


def test_index_flags():
    entries = load_index(TEMPLATE_INDEX)
    assert {e.file for e in entries if e.dangerous} == {"SECURITY.md", "PRIVACY.md"}
    assert {e.file for e in entries if e.user_facing} == {"PRODUCT.md", "EXPERIENCE.md", "DESIGN.md", "ACCESSIBILITY.md"}


def test_roundtrip_exact(tmp_path):
    p = tmp_path / "index.md"
    p.write_text(TEMPLATE_INDEX.read_text())
    save_index(p, load_index(p))
    assert p.read_text() == TEMPLATE_INDEX.read_text()


def test_update_and_entry(tmp_path):
    p = tmp_path / "index.md"
    p.write_text(TEMPLATE_INDEX.read_text())
    entries = load_index(p)
    e = canon.entry(entries, "DESIGN.md")
    e.state, e.reason = "not-applicable", "CLI, no graphical UI"
    save_index(p, entries)
    assert canon.entry(load_index(p), "DESIGN.md").reason == "CLI, no graphical UI"
    with pytest.raises(MasterworkError):
        canon.entry(entries, "NOPE.md")


def test_malformed_index_clear_error(initialized):
    idx = paths(initialized).index
    idx.write_text(idx.read_text().replace("state: undecided", "state: &x undecided", 1))
    code, out = run_mw(initialized, "migrate", "check")
    assert code == 1 and "index.md:" in out and "Traceback" not in out


def test_the_index_round_trips_text_that_is_not_ascii(tmp_path, monkeypatch):
    """The index is read and written as UTF-8 even where the platform's default encoding is not."""
    import importlib
    import locale

    latin = lambda do_setlocale=True: "latin-1"  # noqa: E731
    monkeypatch.setattr(locale, "getpreferredencoding", latin)
    try:  # Python 3.9's io takes its default from here
        monkeypatch.setattr(importlib.import_module("_bootlocale"), "getpreferredencoding", latin)
    except ImportError:
        pass
    p = tmp_path / "index.md"
    p.write_bytes(TEMPLATE_INDEX.read_bytes())
    entries = load_index(p)
    reason = "Kein grafisches Fenster — nur ein Terminal, für 日本語 auch"
    canon.entry(entries, "DESIGN.md").state = "not-applicable"
    canon.entry(entries, "DESIGN.md").reason = reason
    save_index(p, entries)
    assert reason.encode("utf-8") in p.read_bytes()
    assert canon.entry(load_index(p), "DESIGN.md").reason == reason
