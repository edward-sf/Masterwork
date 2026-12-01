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
