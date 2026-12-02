"""Every test the project documents cite by name exists (brief B-0028).

The documents in masterwork/canon/ back each claim of what code enforces with the tests that hold it. A test
renamed or removed would leave a claim pointing at nothing, so each whole `test_...` name cited there must be
a test function, or a test file's name, under tests/. A name followed by `.py` or `*`, or ending in `_`, is a
file or a prefix, not a test, and is not checked.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CITED = re.compile(r"\btest_[A-Za-z0-9_]+\b(?!\.py)(?!\*)")
DEFINED = re.compile(r"^\s*def (test_[A-Za-z0-9_]+)\(", re.MULTILINE)


def cited():
    found = {}
    for path in sorted((ROOT / "masterwork" / "canon").rglob("*.md")):
        for name in CITED.findall(path.read_text(encoding="utf-8")):
            if not name.endswith("_"):
                found.setdefault(name, set()).add(str(path.relative_to(ROOT)))
    return found


def defined():
    names = set()
    for path in (ROOT / "tests").rglob("*.py"):
        names.add(path.stem)
        names.update(DEFINED.findall(path.read_text(encoding="utf-8")))
    return names


def test_the_documents_cite_tests():
    assert len(cited()) > 100  # the check reads the documents it means to


def test_every_cited_test_exists():
    known = defined()
    missing = {name: sorted(where) for name, where in cited().items() if name not in known}
    assert missing == {}, "cited in the project documents but defined nowhere under tests/: %s" % missing


def test_a_renamed_test_is_found(tmp_path, monkeypatch):
    canon = tmp_path / "masterwork" / "canon"
    canon.mkdir(parents=True)
    (canon / "PRODUCT.md").write_text("Tests: `test_gone_away`, `test_state.py`, `test_eval_*`, `test_dispatch`.\n")
    monkeypatch.setattr("test_cited_tests.ROOT", tmp_path)
    assert set(cited()) == {"test_gone_away", "test_dispatch"}
