from __future__ import annotations

from conftest import git_state, run_mw
from masterwork import canonedit, conflicts, package


def make_pkg(root, slug, amends=()):
    package.create(root, slug, slug.upper(), "feature")
    for ref in amends:
        canonedit.declare_amendment(root, slug, ref)


def test_conflict_between_open_packages(initialized):
    before = git_state(initialized)
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#errors"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md#errors"])
    assert conflicts.find(initialized, "b") == [("a", "canon:EXPERIENCE.md#errors", "canon:EXPERIENCE.md#errors")]
    assert git_state(initialized) == before


def test_a_whole_file_overlaps_its_sections(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    assert conflicts.find(initialized, "b") == [("a", "canon:EXPERIENCE.md", "canon:EXPERIENCE.md#export")]


def test_no_conflict_different_sections(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md#import"])
    assert conflicts.find(initialized, "b") == []


def test_unreadable_manifest_skipped(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    make_pkg(initialized, "c", amends=["canon:EXPERIENCE.md"])
    make_pkg(initialized, "d", amends=["canon:EXPERIENCE.md"])
    (package.dir_for(initialized, "c") / "package.md").write_text("not a manifest", encoding="utf-8")
    (package.dir_for(initialized, "d") / "package.md").write_bytes(b"\xff\xfe")
    (package.dir_for(initialized, "a").parent / "Not A Package").mkdir()
    assert [other for other, _, _ in conflicts.find(initialized, "b")] == ["a"]


def test_cli_conflicts(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    code, out = run_mw(initialized, "package", "conflicts", "b")
    assert code == 0 and "a: canon:EXPERIENCE.md overlaps canon:EXPERIENCE.md#export" in out


# --- an adoption touches every project document ---

import pytest  # noqa: E402

DOCUMENTS = package.document_names()


def make_adoption(root, slug):
    package.create(root, slug, slug.upper(), "adoption")


def test_an_adoption_overlaps_every_declared_amendment(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#errors"])
    make_pkg(initialized, "b", amends=["canon:SECURITY.md"])
    make_adoption(initialized, "adopt")
    assert conflicts.find(initialized, "adopt") == [
        ("a", "canon:EXPERIENCE.md", "canon:EXPERIENCE.md#errors"),
        ("b", "canon:SECURITY.md", "canon:SECURITY.md")]


def test_a_package_overlaps_an_open_adoption(initialized):
    make_adoption(initialized, "adopt")
    make_pkg(initialized, "b", amends=["canon:PRIVACY.md#retention"])
    assert conflicts.find(initialized, "b") == [("adopt", "canon:PRIVACY.md#retention", "canon:PRIVACY.md")]


def test_two_adoptions_overlap_on_every_document(initialized):
    make_adoption(initialized, "one")
    make_adoption(initialized, "two")
    found = conflicts.find(initialized, "two")
    assert sorted(ours for _, ours, _ in found) == sorted("canon:%s" % name for name in DOCUMENTS)


def test_an_adoption_and_a_package_with_no_amendments_do_not_overlap(initialized):
    make_adoption(initialized, "adopt")
    make_pkg(initialized, "b")
    assert conflicts.find(initialized, "adopt") == []
    assert conflicts.find(initialized, "b") == []


def test_an_adoption_touches_documents_never_draft_names(initialized):
    make_adoption(initialized, "adopt")
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    drafts = package.dir_for(initialized, "adopt") / "canon"
    drafts.mkdir(exist_ok=True)
    (drafts / "zzmarkerzz.md").write_text("# a draft\n", encoding="utf-8")
    assert "zzmarkerzz" not in repr(conflicts.find(initialized, "b"))
    code, out = run_mw(initialized, "package", "conflicts", "b")
    assert code == 0 and "zzmarkerzz" not in out and "adopt: canon:EXPERIENCE.md overlaps canon:EXPERIENCE.md" in out


def _hand_amend(root, slug, ref):
    path = package.dir_for(root, slug) / "package.md"
    text = path.read_text(encoding="utf-8")
    assert "amends: []" in text
    path.write_text(text.replace("amends: []", "amends:\n  - '%s'" % ref), encoding="utf-8")


def test_an_amendment_is_shown_only_as_a_document_and_section(initialized):
    make_pkg(initialized, "a")
    _hand_amend(initialized, "a", "canon:EXPERIENCE.md#Zz Marker")
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md#errors"])
    found = conflicts.find(initialized, "b")
    assert found == [("a", "canon:EXPERIENCE.md#errors", "canon:EXPERIENCE.md")]
    assert "Zz Marker" not in repr(found)


def test_an_amendment_naming_no_project_document_is_left_out(initialized):
    make_pkg(initialized, "a")
    _hand_amend(initialized, "a", "canon:zzmarkerzz.md")
    make_adoption(initialized, "adopt")
    assert conflicts.find(initialized, "adopt") == []


# --- a drafted or baselined document counts as touched, whether or not it was declared (D-005) ---

import os  # noqa: E402

from masterwork import state  # noqa: E402


def draft(root, slug, name, text="# a draft\n"):
    folder = package.dir_for(root, slug) / "canon"
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")


def test_an_undeclared_draft_overlaps_a_declared_amendment(initialized):
    make_pkg(initialized, "a")
    draft(initialized, "a", "PRODUCT.md")
    make_pkg(initialized, "b", amends=["canon:PRODUCT.md#scope"])
    assert conflicts.find(initialized, "b") == [("a", "canon:PRODUCT.md#scope", "canon:PRODUCT.md")]
    assert conflicts.find(initialized, "a") == [("b", "canon:PRODUCT.md", "canon:PRODUCT.md#scope")]
    code, out = run_mw(initialized, "package", "conflicts", "a")
    assert code == 0 and "b: canon:PRODUCT.md overlaps canon:PRODUCT.md#scope" in out, out


def test_a_drafted_index_overlaps_another_drafted_index(initialized):
    make_pkg(initialized, "a")
    make_pkg(initialized, "b")
    for slug in ("a", "b"):
        canonedit.set_state(initialized, slug, "DESIGN.md", "present")
    assert conflicts.find(initialized, "b") == [("a", "canon:index.md", "canon:index.md")]
    assert conflicts.find(initialized, "a") == [("b", "canon:index.md", "canon:index.md")]


def test_a_baselined_document_counts_as_touched(initialized):
    make_pkg(initialized, "a")
    canonedit.record_baseline(initialized, "a", "EXPERIENCE.md")
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md#errors"])
    assert conflicts.find(initialized, "b") == [("a", "canon:EXPERIENCE.md#errors", "canon:EXPERIENCE.md")]
    m = package.load(initialized, "a")  # a starting point recorded by hand for a name that is not a document
    m.baselines["zzmarkerzz.md"] = None
    package.save(initialized, m)
    assert "zzmarkerzz" not in repr(conflicts.find(initialized, "b"))


def test_a_drafted_document_that_is_a_fifo_or_a_link_counts_and_nothing_is_opened(initialized, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    (outside / "secret.md").write_text("zzmarkerzz\n")
    (outside / "secret.md").chmod(0)  # opening it would fail
    make_pkg(initialized, "a")
    folder = package.dir_for(initialized, "a") / "canon"
    folder.mkdir()
    os.mkfifo(str(folder / "PRODUCT.md"))  # opening it would wait for a writer
    (folder / "DESIGN.md").symlink_to(outside / "secret.md")
    (folder / "SECURITY.md").symlink_to(outside / "nothing-there.md")
    make_pkg(initialized, "b", amends=["canon:PRODUCT.md#scope", "canon:DESIGN.md#palette", "canon:SECURITY.md"])
    try:
        assert sorted(ours for _, ours, _ in conflicts.find(initialized, "b")) == [
            "canon:DESIGN.md#palette", "canon:PRODUCT.md#scope", "canon:SECURITY.md"]
        assert sorted(theirs for _, _, theirs in conflicts.find(initialized, "b")) == [
            "canon:DESIGN.md", "canon:PRODUCT.md", "canon:SECURITY.md"]
    finally:
        (outside / "secret.md").chmod(0o644)
    assert (outside / "secret.md").read_text() == "zzmarkerzz\n"


def test_a_draft_name_outside_the_list_is_never_shown(initialized):
    make_pkg(initialized, "a")
    draft(initialized, "a", "PRODUCT.md")
    draft(initialized, "a", "zzmarkerzz.md")
    draft(initialized, "a", "PRODUCT.md\nzzmarkerzz.md")
    make_pkg(initialized, "b", amends=["canon:PRODUCT.md#scope"])
    found = conflicts.find(initialized, "b") + conflicts.find(initialized, "a")
    assert found and "zzmarkerzz" not in repr(found)
    code, out = run_mw(initialized, "package", "conflicts", "b")
    assert code == 0 and "zzmarkerzz" not in out and "a: canon:PRODUCT.md#scope overlaps canon:PRODUCT.md" in out
    for slug in ("a", "b"):
        state.advance(initialized, slug, "shaping")
    code, out = run_mw(initialized, "package", "advance", "a", "approved")
    assert code == 2 and "zzmarkerzz" not in out and "both change the same part of a document" in out, out
    code, out = run_mw(initialized, "package", "advance", "b", "approved")
    assert code == 2 and "zzmarkerzz" not in out and "both change the same part of a document" in out, out
