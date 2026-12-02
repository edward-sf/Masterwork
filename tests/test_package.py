from __future__ import annotations

import pytest

from conftest import git, git_state, run_mw
from masterwork import MasterworkError, briefs, canon, frontmatter, package, project


def test_create_feature_package(initialized):
    code, _ = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature", "--title", "Export to CSV")
    assert code == 0
    m = package.load(initialized, "export-csv")
    assert (m.state, m.kind, m.screening) == ("draft", "feature", {"security-engineer": "pending", "privacy-engineer": "pending"})


def _status_outside(root, folder):
    lines = git(root, "status", "--porcelain", "--untracked-files=all").splitlines()
    return [line for line in lines if not line[3:].startswith(folder)]


def test_create_with_uncommitted_changes_on_any_branch(initialized):
    git(initialized, "checkout", "-q", "-b", "other")
    (initialized / "README.md").write_text("edited\n")
    (initialized / "wip.txt").write_text("x")
    before = git_state(initialized), _status_outside(initialized, ".masterwork/")
    code, out = run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert (code, out) == (0, "created package x\n")
    assert (git_state(initialized), _status_outside(initialized, ".masterwork/")) == before
    assert (initialized / "README.md").read_text() == "edited\n" and (initialized / "wip.txt").read_text() == "x"


@pytest.mark.parametrize("kind", ["feature", "adoption"])
def test_create_writes_only_the_package_folder(git_repo, kind):
    assert run_mw(git_repo, "package", "create", "x", "--kind", kind, "--title", "t")[0] == 0
    assert (package.dir_for(git_repo, "x") / "package.md").is_file()
    assert package.dir_for(git_repo, "x") == git_repo / ".masterwork" / "packages" / "x"
    assert not (git_repo / "masterwork").exists() and not (git_repo / ".gitignore").exists()


@pytest.mark.parametrize("broken", ["write_text", "brief"])
def test_a_failed_create_removes_only_its_own_folder(initialized, monkeypatch, broken):
    b = briefs.create(initialized, "Export")
    run_mw(initialized, "package", "create", "kept", "--kind", "feature", "--title", "t")

    def boom(*args, **kwargs):
        raise OSError("disk is full")
    if broken == "brief":
        monkeypatch.setattr(briefs, "set_status", boom)
    else:
        monkeypatch.setattr(package, "save", boom)
    code, out = run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t", "--brief", b.id)
    assert code == 1 and "disk is full" in out
    assert sorted(p.name for p in project.paths(initialized).packages.iterdir()) == ["kept"]
    assert briefs.get(initialized, b.id).status == "proposed"
    assert package.current(initialized) == "kept"


def test_adoption_gets_drafted_index(initialized):
    run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert (package.dir_for(initialized, "adopt") / "canon/index.md").exists()


def test_feature_has_no_drafted_index(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert not (package.dir_for(initialized, "x") / "canon").exists()


@pytest.mark.parametrize("slug", ["Export", "a b", "../x", "a/b", "", "-x", "x" * 50])
def test_unsafe_slug_refused(initialized, slug):
    code, out = run_mw(initialized, "package", "create", slug, "--kind", "feature", "--title", "t")
    assert code == 2 and "[a-z0-9]" in out
    assert not project.paths(initialized).packages.exists()


@pytest.mark.parametrize("command", [
    ("package", "advance", "SLUG", "shaping"), ("package", "amend", "SLUG", "--reason", "r"),
    ("package", "resume", "SLUG"), ("package", "status", "SLUG"), ("package", "finish", "SLUG"),
    ("package", "abandon", "SLUG"), ("package", "conflicts", "SLUG"),
    ("screening", "record", "SLUG", "security-engineer", "clear", "n"),
    ("screening", "reviewed", "SLUG", "security-engineer", "n"), ("canon", "amend", "SLUG", "canon:DESIGN.md"),
    ("canon", "set-state", "SLUG", "DESIGN.md", "present"),
    ("escalation", "open", "SLUG", "--roles", "visual-designer", "--artifacts", "canon:DESIGN.md", "--question", "q"),
    ("escalation", "resolve", "SLUG", "E-001", "--decision", "d"), ("escalation", "paused-roles", "SLUG"),
    ("escalation", "settle", "SLUG", "E-001", "--owner-role", "visual-designer", "--decision", "d"),
], ids=lambda c: "-".join(c[:2]))
def test_every_command_refuses_an_unsafe_package_name(initialized, command):
    args = ["../escape" if a == "SLUG" else a for a in command]
    code, out = run_mw(initialized, *args)
    assert code == 2 and "unsafe package name" in out, out
    assert not (initialized / ".masterwork" / "escape").exists()


def test_duplicate_package_refused(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    spec = package.dir_for(initialized, "x") / "spec.md"
    spec.write_text("my work\n", encoding="utf-8")
    code, out = run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert code == 2 and out.startswith("refused:") and "already exists" in out
    assert spec.read_text(encoding="utf-8") == "my work\n"


@pytest.mark.parametrize("kind", ["bugfix", "greenfield", "epic"])
def test_unknown_kind_refused(initialized, kind):
    code, out = run_mw(initialized, "package", "create", "x", "--kind", kind, "--title", "t")
    assert code == 2 and "feature, adoption" in out
    assert not package.dir_for(initialized, "x").exists()


@pytest.mark.parametrize("kind", ["feature", "adoption"])
def test_privacy_not_applicable_in_the_project_index_sets_screening_na(initialized, kind):
    idx = initialized / "masterwork/canon/index.md"
    entries = canon.load_index(idx)
    canon.entry(entries, "PRIVACY.md").state = "not-applicable"
    canon.entry(entries, "PRIVACY.md").reason = "no personal data"
    canon.save_index(idx, entries)
    run_mw(initialized, "package", "create", "x", "--kind", kind, "--title", "t")
    assert package.load(initialized, "x").screening == {"security-engineer": "pending", "privacy-engineer": "n/a"}


def test_manifest_schema_version_is_3_and_has_no_base(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    text = (package.dir_for(initialized, "x") / "package.md").read_text(encoding="utf-8")
    meta, _ = frontmatter.split(text, "package.md")
    assert meta["schema_version"] == 3 and "base" not in meta


def test_a_new_package_has_an_empty_production_record(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    meta, _ = frontmatter.split((package.dir_for(initialized, "x") / "package.md").read_text(encoding="utf-8"),
                                "package.md")
    assert (meta["approved_plan_sha256"], meta["last_step"], meta["last_answer"], meta["production"]) == (
        None, 0, 0, {})
    assert list(meta)[-5:] == ["approved_plan_sha256", "last_step", "last_answer", "production", "plan_read"]
    assert meta["plan_read"] is None


def _set_version(root, slug, version):
    f = package.dir_for(root, slug) / "package.md"
    meta, body = frontmatter.split(f.read_text(encoding="utf-8"), "package.md")
    meta["schema_version"] = version
    if version < 3:  # a version 2 file has none of the production keys
        for key in ("approved_plan_sha256", "last_step", "production"):
            del meta[key]
    f.write_text(frontmatter.join(meta, body), encoding="utf-8")
    return f


def test_a_version_2_package_loads_works_and_is_saved_as_version_3(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = _set_version(initialized, "x", 2)
    m = package.load(initialized, "x")
    assert (m.schema_version, m.approved_plan_sha256, m.last_step, m.production) == (2, None, 0, {})
    assert run_mw(initialized, "package", "advance", "x", "shaping") == (0, "package x is now shaping\n")
    meta, _ = frontmatter.split(f.read_text(encoding="utf-8"), "package.md")
    assert meta["schema_version"] == 3 and meta["production"] == {} and meta["state"] == "shaping"


def test_a_package_from_a_newer_masterwork_is_turned_away_before_anything_changes(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = _set_version(initialized, "x", 4)
    before = f.read_bytes()
    for command in (("package", "advance", "x", "shaping"), ("package", "abandon", "x"),
                    ("production", "start", "x"), ("screening", "record", "x", "security-engineer", "clear", "n")):
        assert run_mw(initialized, *command) == (
            1, ".masterwork/packages/x/package.md: schema_version 4 is newer than this Masterwork supports (3); "
               "update the plugin\n")
    assert f.read_bytes() == before and f.is_file()


@pytest.mark.parametrize("key, value", [("last_step", "true"), ("last_step", "-1"), ("last_step", "many"),
                                        ("production", "[]"), ("approved_plan_sha256", "12")])
def test_a_production_field_of_the_wrong_kind_is_a_malformed_manifest(initialized, key, value):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = package.dir_for(initialized, "x") / "package.md"
    lines = [("%s: %s" % (key, value) if ln.startswith(key + ":") else ln) for ln in f.read_text().splitlines()]
    f.write_text("\n".join(lines) + "\n")
    code, out = run_mw(initialized, "package", "status", "x")
    assert code == 1 and out.startswith("package.md: ") and key in out


def test_manifest_round_trip_and_key_order(initialized):
    from masterwork import briefs
    b = briefs.create(initialized, "Export to CSV")
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "A: title", "--owner", "me", "--brief", b.id)
    m = package.load(initialized, "x")
    m.escalations = [package.Escalation("E-001", "ruling", ["technical-architect"], ["canon:ARCHITECTURE.md"], "Which db?")]
    m.amends = ["canon:ARCHITECTURE.md"]
    package.save(initialized, m)
    again = package.load(initialized, "x")
    assert again == m and again.title == "A: title" and again.escalations[0].klass == "ruling"
    text = (package.dir_for(initialized, "x") / "package.md").read_text(encoding="utf-8")
    keys = [ln.split(":")[0] for ln in text.splitlines()[1:] if ln and not ln.startswith((" ", "-", "#"))]
    assert keys[:13] == ["schema_version", "slug", "title", "kind", "state", "owner", "brief", "amends",
                         "baselines", "screening", "escalations", "approved_spec_sha256", "tracker"]
    assert keys[13:18] == ["approved_plan_sha256", "last_step", "last_answer", "production", "plan_read"]
    assert "class: ruling" in text


def test_spec_sha256_changes_with_spec(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    a = package.spec_sha256(initialized, "x")
    (package.dir_for(initialized, "x") / "spec.md").write_text("changed\n", encoding="utf-8")
    assert package.spec_sha256(initialized, "x") != a and len(a) == 64


def test_malformed_manifest_clear_error(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = package.dir_for(initialized, "x") / "package.md"; f.write_text(f.read_text().replace("state: draft", "state: [unclosed"))
    code, out = run_mw(initialized, "package", "status", "x")
    assert code == 1 and "package.md:" in out and "Traceback" not in out


def test_missing_package_names_it(initialized):
    with pytest.raises(MasterworkError, match="ghost"):
        package.load(initialized, "ghost")
    assert run_mw(initialized, "package", "status", "ghost") == (
        2, "refused: no open package named ghost. There are no open packages.\n")


def test_resume_refuses_an_unknown_package(initialized):
    assert run_mw(initialized, "package", "resume", "nope") == (
        2, "refused: no open package named nope. There are no open packages.\n")
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert run_mw(initialized, "package", "resume", "nope") == (
        2, "refused: no open package named nope. Open packages: x.\n")
    assert run_mw(initialized, "package", "resume", "x") == (0, "resumed package x (draft)\n")
    assert run_mw(initialized, "package", "resume") == (0, "resumed package x (draft)\n")


def test_status_lists_packages(initialized):
    assert run_mw(initialized, "package", "status") == (0, "no packages\n")
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "Thing")
    run_mw(initialized, "package", "create", "b", "--kind", "adoption", "--title", "Adopt")
    broken = project.paths(initialized).packages / "c"
    broken.mkdir()
    (broken / "package.md").write_text("not a manifest", encoding="utf-8")
    code, out = run_mw(initialized, "package", "status")
    assert code == 0 and out.startswith("b: Adopt\n"), out  # no name: the current package
    package.clear_current(initialized, "b")
    assert run_mw(initialized, "package", "status") == (
        0, "b  draft  adoption  Adopt\nc  unreadable  -  -\nx  draft  feature  Thing\n")


def test_status_one_package(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "Thing")
    code, out = run_mw(initialized, "package", "status", "x")
    assert code == 0 and "state: draft" in out and "base:" not in out and "security-engineer=pending" in out




# --- where packages live, and which one is current ---

def test_create_outside_a_git_repository(tmp_path):
    assert run_mw(tmp_path, "migrate", "check") == (0, "schema ok\n")
    code, out = run_mw(tmp_path, "package", "create", "demo", "--kind", "feature", "--title", "Demo")
    assert (code, out) == (0, "created package demo\n")
    assert (tmp_path / ".masterwork/packages/demo/package.md").is_file() and not (tmp_path / ".git").exists()


def _two_packages(root):
    for slug in ("first", "second"):
        code, out = run_mw(root, "package", "create", slug, "--kind", "feature", "--title", slug.title())
        assert code == 0, out
    return root


def test_create_and_resume_set_the_current_package(initialized):
    _two_packages(initialized)
    pointer = project.paths(initialized).current
    assert pointer == initialized / ".masterwork" / "current"
    assert package.current(initialized) == "second" and pointer.read_text() == "second\n"
    assert run_mw(initialized, "package", "resume", "first") == (0, "resumed package first (draft)\n")
    assert package.current(initialized) == "first"


def test_create_refuses_a_workfile_folder_that_is_a_symlink(tmp_path, tmp_path_factory):
    """Finish refuses a linked .masterwork, so create says so first, in plain words, and writes nothing."""
    store = tmp_path_factory.mktemp("store")
    (tmp_path / ".masterwork").symlink_to(store, target_is_directory=True)
    code, out = run_mw(tmp_path, "package", "create", "demo", "--kind", "feature", "--title", "Demo")
    assert code == 2 and out.startswith("refused: .masterwork is a symbolic link")
    assert "Replace the link with a real folder, then start again" in out
    assert list(store.iterdir()) == []


@pytest.mark.parametrize("pointer", ["", "../x\n", "gone\n", "first\nsecond\n", b"\xff\xfe", None],
                         ids=["empty", "junk", "abandoned", "two-names", "not-text", "a-folder"])
def test_a_stale_or_broken_current_pointer_means_no_current_package(initialized, pointer):
    _two_packages(initialized)
    run_mw(initialized, "package", "create", "gone", "--kind", "feature", "--title", "t")
    assert run_mw(initialized, "package", "abandon", "gone")[0] == 0
    current = project.paths(initialized).current
    if current.exists():
        current.unlink()
    if pointer is None:
        current.mkdir()
    elif isinstance(pointer, bytes):
        current.write_bytes(pointer)
    else:
        current.write_text(pointer, encoding="utf-8")
    assert package.current(initialized) is None
    assert run_mw(initialized, "package", "advance", "shaping") == (
        2, "refused: no package is in progress right now. Open packages: first, second. "
           "Name one, or ask to resume one.\n")
    assert package.load(initialized, "first").state == package.load(initialized, "second").state == "draft"


def test_with_no_open_packages_the_refusal_says_so(initialized):
    assert run_mw(initialized, "package", "advance", "shaping") == (
        2, "refused: no package is in progress right now. There are no open packages.\n")


def test_list_marks_the_current_package(initialized):
    assert run_mw(initialized, "package", "list") == (0, "no open packages\n")
    _two_packages(initialized)
    (project.paths(initialized).packages / "empty").mkdir()  # holds no package, so it is not open
    assert run_mw(initialized, "package", "list") == (
        0, "  first  draft  feature  First\n* second  draft  feature  Second\n")
    assert package.open_names(initialized) == ["first", "second"]
    package.clear_current(initialized, "second")
    assert run_mw(initialized, "package", "list") == (
        0, "  first  draft  feature  First\n  second  draft  feature  Second\n")


def test_brief_then_first_package_on_a_fresh_repo(git_repo):
    code, out = run_mw(git_repo, "brief", "create", "--title", "first")
    assert code == 0, out
    before = git_state(git_repo)
    code, out = run_mw(git_repo, "package", "create", "first", "--kind", "feature", "--title", "t",
                       "--brief", "B-0001")
    assert code == 0, out
    assert briefs.get(git_repo, "B-0001").package == "first" and git_state(git_repo) == before


def test_a_version_3_manifest_without_the_plan_read_field_loads(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = package.dir_for(initialized, "x") / "package.md"
    meta, body = frontmatter.split(f.read_text(encoding="utf-8"), "package.md")
    assert meta["schema_version"] == 3 and meta["plan_read"] is None
    del meta["plan_read"]  # as written before the field existed
    f.write_text(frontmatter.join(meta, body), encoding="utf-8")
    m = package.load(initialized, "x")
    assert m.plan_read is None
    package.save(initialized, m)
    assert frontmatter.split(f.read_text(encoding="utf-8"), "package.md")[0]["plan_read"] is None


@pytest.mark.parametrize("value", [
    "plan_read: clear", "plan_read: []", "plan_read:\n  outcome: clear",
    "plan_read:\n  outcome: maybe\n  sha256: %s" % ("a" * 64), "plan_read:\n  outcome: clear\n  sha256: short",
    "plan_read:\n  outcome: clear\n  sha256: %s" % ("A" * 64),
    "plan_read:\n  outcome: clear\n  sha256: %s\n  more: 1" % ("a" * 64)])
def test_a_plan_read_field_of_the_wrong_kind_is_a_malformed_manifest(initialized, value):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    f = package.dir_for(initialized, "x") / "package.md"
    lines = [(value if ln.startswith("plan_read:") else ln) for ln in f.read_text().splitlines()]
    f.write_text("\n".join(lines) + "\n")
    code, out = run_mw(initialized, "package", "status", "x")
    assert code == 1 and out.startswith("package.md: ") and "plan_read" in out


def test_the_current_pointer_is_read_through_read_bounded(initialized, tmp_path_factory):
    import os

    from masterwork import project

    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 0
    pointer = project.paths(initialized).current
    assert package.current(initialized) == "x"
    outside = tmp_path_factory.mktemp("outside") / "current"
    outside.write_text("x\n", encoding="utf-8")
    pointer.unlink()
    pointer.symlink_to(outside)
    assert package.current(initialized) is None
    pointer.unlink()
    os.mkfifo(str(pointer))  # opening it to read would block forever
    assert package.current(initialized) is None
    pointer.unlink()
    pointer.write_text("x" + " " * 300 + "\n", encoding="utf-8")
    assert package.current(initialized) is None


def test_one_test_says_what_a_package_name_is():
    assert package.is_name("add-json") and package.is_name("a" * 49)
    for name in ("", "Add", "a_b", "-a", "a" * 50, "a\n", ".a", "a b"):
        assert not package.is_name(name)
