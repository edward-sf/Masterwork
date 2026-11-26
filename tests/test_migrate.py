from __future__ import annotations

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
    pkg.mkdir()
    (pkg / "package.md").write_text("---\ntitle: x\n---\nbody\n")
    assert any("package.md" in m and "missing" in m for m in migrate.check(initialized))


def test_migrate_check_uninitialized(git_repo):
    assert migrate.check(git_repo) == []
