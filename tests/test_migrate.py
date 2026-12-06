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


# --- fixed text only, every file through read_bounded ---

import os  # noqa: E402

from masterwork import package, project  # noqa: E402

MARKER = "zzmarkerzz"
ODD = ("{n} folders in .masterwork/packages have names Masterwork does not use, so they were not checked; package "
       "names use lowercase letters, digits and hyphens")
UNREADABLE = "%s: could not be read as an ordinary UTF-8 text file"


def _odd_folders(root):
    packages = paths(root).packages
    made = 0
    for name in ("Capital-%s" % MARKER, "under_score_%s" % MARKER, "line-%s\n" % MARKER):
        try:
            os.makedirs(str(packages / name))
        except OSError:
            continue
        (packages / name / "package.md").write_text("---\ntitle: %s\n---\n" % MARKER, encoding="utf-8")
        (packages / name / "production-plan.md").write_text(PLAN % 9, encoding="utf-8")
        made += 1
    return made


def test_migrate_check_never_opens_or_names_a_folder_outside_the_pattern(initialized, monkeypatch):
    made = _odd_folders(initialized)
    opened = []
    real = project.read_bounded

    def spy(root, path, limit=project.MAX_READ):
        opened.append(str(path))
        return real(root, path, limit)

    monkeypatch.setattr(project, "read_bounded", spy)
    assert migrate.check(initialized) == [ODD.format(n=made)]
    assert not any(MARKER in p for p in opened)
    code, out = run_mw(initialized, "migrate", "check")
    assert code == 1 and MARKER not in out


def test_one_odd_folder_is_named_in_the_singular(initialized):
    (paths(initialized).packages / ("Capital-%s" % MARKER)).mkdir(parents=True)
    (paths(initialized).packages / ("Capital-%s" % MARKER) / "package.md").write_text("x", encoding="utf-8")
    assert migrate.check(initialized) == [
        "1 folder in .masterwork/packages has a name Masterwork does not use, so it was not checked; package names "
        "use lowercase letters, digits and hyphens"]


def test_migrate_check_reports_a_malformed_file_by_line_number_only(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    p = paths(initialized)
    p.config.write_text("schema_version: [%s\n" % MARKER, encoding="utf-8")
    p.index.write_text("---\nartifacts: [%s\n---\n" % MARKER, encoding="utf-8")
    (p.packages / "x" / "package.md").write_text("%s with no header\n" % MARKER, encoding="utf-8")
    (p.packages / "x" / "production-plan.md").write_text("---\n\t%s\n---\n" % MARKER, encoding="utf-8")
    found = migrate.check(initialized)
    assert [line.split(":")[0] for line in found] == [
        "masterwork/config.yaml", "masterwork/canon/index.md", ".masterwork/packages/x/package.md",
        ".masterwork/packages/x/production-plan.md"]
    for line in found:
        assert line.split(": ", 1)[1].startswith("line ") and line.endswith(" could not be read")
    assert MARKER not in repr(found)


def test_migrate_check_reads_every_file_through_read_bounded(initialized, tmp_path_factory, monkeypatch):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    p = paths(initialized)
    files = {"masterwork/config.yaml": p.config, "masterwork/canon/index.md": p.index,
             ".masterwork/packages/x/package.md": p.packages / "x" / "package.md"}
    outside = tmp_path_factory.mktemp("outside") / "elsewhere"
    outside.write_text("---\nschema_version: %s\n---\n" % MARKER, encoding="utf-8")
    for label, f in files.items():
        original = f.read_bytes()
        f.unlink()
        f.symlink_to(outside)
        assert UNREADABLE % label in migrate.check(initialized)
        f.unlink()
        os.mkfifo(str(f))  # opening it to read would block forever
        assert UNREADABLE % label in migrate.check(initialized)
        f.unlink()
        f.write_bytes(b"\xff\xfe")
        assert UNREADABLE % label in migrate.check(initialized)
        f.write_bytes(original)
    assert MARKER not in repr(migrate.check(initialized))
    monkeypatch.setattr(project, "MAX_READ", 8)
    monkeypatch.setattr(package, "MANIFEST_LIMIT", 8)
    found = migrate.check(initialized)
    assert found == [UNREADABLE % label for label in files]
