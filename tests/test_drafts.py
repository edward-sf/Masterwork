"""Drafts read once, with a size limit, and refused when they hold a full path or a character that does not print.

These checks run at every finish, by hand and adoption included, and at the final checks of a run."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, drafts, escalation, package, screening, state

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
SLUG = "export-csv"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


@pytest.fixture
def approved(feature_pkg):
    state.advance(feature_pkg, SLUG, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, SLUG, role, "clear", "ok")
    state.advance(feature_pkg, SLUG, "approved")
    return feature_pkg


def draft(root, rel, text):
    f = package.dir_for(root, SLUG) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


def finish_refused(root):
    code, out = run_mw(root, "package", "finish", SLUG)
    assert code == 2 and out.startswith("refused: "), out
    return out[len("refused: "):]


def test_read_returns_every_document_and_decision_draft_by_name(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n")
    draft(approved, "adrs/01-use-csv.md", "---\ntitle: Use CSV\n---\nBody.\n")
    texts, problems = drafts.read(approved, SLUG)
    assert problems == []
    assert texts == {"canon/PRODUCT.md": b"# Product\n", "adrs/01-use-csv.md": b"---\ntitle: Use CSV\n---\nBody.\n"}


def test_a_draft_holding_the_project_or_home_path_is_refused_by_kind(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nLine two.\nSee %s/src.\n" % approved)
    draft(approved, "adrs/01-use-csv.md", "---\ntitle: Use CSV\n---\nIn %s/notes.\n" % os.path.expanduser("~"))
    out = finish_refused(approved)
    assert out.startswith("2 problems in the drafts of package export-csv, so nothing was recorded.\n")
    assert "draft problem: the full path of the project folder, in PRODUCT.md, line 4\n" in out
    assert "draft problem: the full path of your home folder, in 01-use-csv.md, line 4\n" in out
    assert str(approved) not in out and os.path.expanduser("~") not in out
    assert not (approved / "masterwork" / "canon" / "PRODUCT.md").exists()


def test_a_draft_with_a_character_that_does_not_print_is_refused_by_line_and_code_point(approved):
    draft(approved, "canon/PRODUCT.md", "# Product\n\nA​hidden word.\n")
    out = finish_refused(approved)
    assert "draft problem: a character that does not print (U+200B), in PRODUCT.md, line 3\n" in out
    assert out.endswith("Ask the Role that owns each document to redo its draft without these problems, then run "
                        "mw package finish export-csv again.\n")


def test_a_draft_larger_than_the_limit_is_refused(approved, monkeypatch):
    monkeypatch.setattr(drafts, "DRAFT_LIMIT", 10)
    draft(approved, "canon/PRODUCT.md", "# Product, longer than ten bytes\n")
    assert "draft problem: PRODUCT.md is larger than 1 MiB\n" in finish_refused(approved)


def test_a_draft_behind_a_link_is_refused(approved, tmp_path):
    outside = tmp_path / "elsewhere.md"
    outside.write_text("# Elsewhere\n")
    d = package.dir_for(approved, SLUG) / "canon"
    d.mkdir()
    os.symlink(str(outside), str(d / "PRODUCT.md"))
    assert "symbolic link" in finish_refused(approved)
    texts, problems = drafts.read(approved, SLUG)
    assert texts == {} and problems == ["PRODUCT.md is a symbolic link or not a regular file"]


def test_a_draft_name_that_cannot_be_shown_is_counted(approved):
    draft(approved, "adrs/Weird Name!.md", "---\ntitle: T\n---\nIn %s.\n" % approved)
    out = finish_refused(approved)
    assert "draft problem: the full path of the project folder, in a draft whose name cannot be shown\n" in out
    assert "Weird" not in out


def test_draft_problems_are_listed_at_most_50_then_a_count(approved):
    draft(approved, "canon/PRODUCT.md", "".join("line %d ​\n" % n for n in range(60)))
    out = finish_refused(approved)
    assert out.startswith("60 problems in the drafts")
    assert out.count("draft problem:") == 50
    assert "and 10 more problems, not listed; fix the ones above, then run mw package finish export-csv again\n" in out


def test_no_finish_refusal_repeats_a_draft(approved):
    draft(approved, "canon/PRODUCT.md", "# zzmarkerzz %s\n" % approved)
    assert "zzmarkerzz" not in finish_refused(approved)


def test_finish_writes_the_bytes_it_checked(approved, monkeypatch):
    f = draft(approved, "canon/PRODUCT.md", "# Product, as checked\n")
    real = drafts.read

    def read_then_change(root, slug):
        found = real(root, slug)
        f.write_text("# Product, changed after the check\n", encoding="utf-8")
        return found

    monkeypatch.setattr(drafts, "read", read_then_change)
    code, out = run_mw(approved, "package", "finish", SLUG)
    assert code == 0, out
    assert (approved / "masterwork" / "canon" / "PRODUCT.md").read_text() == "# Product, as checked\n"


def test_the_checks_hold_for_an_adoption_too(initialized):
    code, out = run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    d = package.dir_for(initialized, "adopt") / "canon"
    (d / "PRODUCT.md").write_text("# Product %s\n" % initialized, encoding="utf-8")
    with pytest.raises(GuardError) as exc:
        drafts.refuse_problems(initialized, "adopt", "mw package finish adopt")
    assert "draft problem: the full path of the project folder, in PRODUCT.md, line 1" in str(exc.value)


def test_shown_names_only_documents_and_plain_names():
    assert drafts.shown("canon/PRIVACY.md") == "PRIVACY.md"
    assert drafts.shown("adrs/01-use-csv.md") == "01-use-csv.md"
    assert drafts.shown("canon/NOTES.md") is None
    assert drafts.shown("adrs/Use CSV.md") is None
    assert drafts.shown("adrs/%s.md" % ("a" * 300)) is None
