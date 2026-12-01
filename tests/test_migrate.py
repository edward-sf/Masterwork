from __future__ import annotations

import pytest
from conftest import run_mw

from masterwork import migrate
from masterwork.project import paths


def test_migrate_check_ok(initialized):
    assert migrate.check(initialized) == []
    assert run_mw(initialized, "migrate", "check") == (0, "schema ok\n")


def test_migrate_check_flags_newer_schema(initialized):
    cfg = paths(initialized).config
    cfg.write_text(cfg.read_text().replace("schema_version: 1", "schema_version: 9"))
    assert any("config.yaml" in m for m in migrate.check(initialized))
    code, out = run_mw(initialized, "migrate", "check")
    assert code == 1 and "config.yaml" in out


def test_migrate_check_flags_missing_and_package(initialized):
    pkg = paths(initialized).packages / "x"
    pkg.mkdir(parents=True)
    (pkg / "package.md").write_text("---\ntitle: x\n---\nbody\n")
    assert any("package.md" in m and "missing" in m for m in migrate.check(initialized))


def test_migrate_check_flags_a_package_on_an_old_schema(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    assert migrate.check(initialized) == []  # config.yaml at 1 is fine, and so is a new package
    f = paths(initialized).packages / "x" / "package.md"
    f.write_text(f.read_text().replace("schema_version: 3", "schema_version: 1"))
    assert migrate.check(initialized) == [
        ".masterwork/packages/x/package.md: written by an older Masterwork; start a new package"]


def test_a_version_2_package_is_no_problem_because_it_is_upgraded_when_saved(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    f = paths(initialized).packages / "x" / "package.md"
    f.write_text(f.read_text().replace("schema_version: 3", "schema_version: 2"))
    assert migrate.check(initialized) == []


PLAN = "---\nschema_version: %s\ntasks:\n  - id: a\n    format: standard\n---\nprose\n"


@pytest.mark.parametrize("file, newer", [("config", 2), ("index", 2), ("package", 4), ("plan", 2)])
def test_each_file_kind_has_its_own_newest_schema(initialized, file, newer):
    assert migrate.SCHEMA_VERSIONS == {"config": 1, "index": 1, "package": 3, "plan": 1}
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    p = paths(initialized)
    (p.packages / "x" / "production-plan.md").write_text(PLAN % 1)
    assert migrate.check(initialized) == []
    f = {"config": p.config, "index": p.index, "package": p.packages / "x" / "package.md",
         "plan": p.packages / "x" / "production-plan.md"}[file]
    old = "schema_version: %d" % migrate.SCHEMA_VERSIONS[file]
    f.write_text(f.read_text().replace(old, "schema_version: %d" % newer))
    (problem,) = migrate.check(initialized)
    assert "schema_version %d is newer" % newer in problem


def test_migrate_check_skips_a_plan_that_is_a_link_or_not_a_regular_file(initialized, tmp_path_factory):
    import os
    outside = tmp_path_factory.mktemp("outside") / "plan.md"
    outside.write_text(PLAN % 9)
    for slug in ("linked", "pipe", "folder"):
        assert run_mw(initialized, "package", "create", slug, "--kind", "feature", "--title", "t")[0] == 0
    packages = paths(initialized).packages
    (packages / "linked" / "production-plan.md").symlink_to(outside)
    os.mkfifo(str(packages / "pipe" / "production-plan.md"))  # opening it to read would block forever
    (packages / "folder" / "production-plan.md").mkdir()
    assert migrate.check(initialized) == []


def test_migrate_check_reports_an_unreadable_plan_by_line_number_only(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    (paths(initialized).packages / "x" / "production-plan.md").write_text(
        "---\nschema_version: 1\ntasks: {zzmarkerzz: 1}\n---\n")
    assert migrate.check(initialized) == [
        ".masterwork/packages/x/production-plan.md: line 3 could not be read"]


def test_migrate_check_uninitialized(git_repo):
    assert migrate.check(git_repo) == []


def test_migrate_check_never_reads_a_plans_body(initialized, monkeypatch):
    """The check runs at session start, so it reads a plan's header for its version and nothing more."""
    from masterwork import plan
    for name in ("examine", "problems", "load", "_check", "_body"):
        monkeypatch.setattr(plan, name, lambda *a, **k: pytest.fail("the plan's body was checked"))
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    f = paths(initialized).packages / "x" / "production-plan.md"
    f.write_text(PLAN % 1 + "\n## not-a-task\n<!-- zzmarkerzz -->\n\u200b\n")  # a body mw would refuse
    assert migrate.check(initialized) == []
    assert run_mw(initialized, "migrate", "check") == (0, "schema ok\n")
    f.write_text(PLAN % 2 + "\n## not-a-task\n<!-- zzmarkerzz -->\n")
    code, out = run_mw(initialized, "migrate", "check")
    assert code == 1 and "schema_version 2 is newer" in out and "zzmarkerzz" not in out and out.count("\n") == 1
