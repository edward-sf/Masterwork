from __future__ import annotations

from conftest import run_mw
from masterwork import canonedit, conflicts, gitops, package


def make_pkg(root, slug, amends=()):
    package.create(root, slug, slug.upper(), "feature")
    for ref in amends:
        canonedit.declare_amendment(root, slug, ref)
    gitops.checkout(root, "main")


def test_conflict_between_open_packages(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    assert conflicts.find(initialized, "b") == [("a", "canon:EXPERIENCE.md", "canon:EXPERIENCE.md#export")]


def test_no_conflict_different_sections(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md#import"])
    assert conflicts.find(initialized, "b") == []


def test_prepared_for_delivery_and_unreadable_skipped(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    make_pkg(initialized, "c", amends=["canon:EXPERIENCE.md"])
    gitops.checkout(initialized, "masterwork/a")
    gitops.run(initialized, "rm", "-rq", "masterwork/packages/a")
    gitops.run(initialized, "commit", "-qm", "masterwork: prepare delivery of a")
    gitops.checkout(initialized, "masterwork/c")
    (package.dir_for(initialized, "c") / "package.md").write_text("not a manifest", encoding="utf-8")
    gitops.run(initialized, "commit", "-qam", "break")
    gitops.checkout(initialized, "main")
    assert conflicts.find(initialized, "b") == []


def test_remote_branch_considered_and_deduplicated(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    gitops.run(initialized, "update-ref", "refs/remotes/origin/masterwork/a", "masterwork/a")
    assert len(conflicts.find(initialized, "b")) == 1  # local + remote pair counted once
    gitops.run(initialized, "branch", "-D", "masterwork/a")
    assert conflicts.find(initialized, "b") == [("a", "canon:EXPERIENCE.md", "canon:EXPERIENCE.md#export")]


def test_cli_conflicts(initialized):
    make_pkg(initialized, "a", amends=["canon:EXPERIENCE.md#export"])
    make_pkg(initialized, "b", amends=["canon:EXPERIENCE.md"])
    code, out = run_mw(initialized, "package", "conflicts", "b")
    assert code == 0 and "a: canon:EXPERIENCE.md overlaps canon:EXPERIENCE.md#export" in out
