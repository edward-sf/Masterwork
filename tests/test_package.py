from __future__ import annotations

import pytest

from conftest import run_mw
from masterwork import MasterworkError, gitops, package


def test_create_feature_package(initialized):
    code, _ = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature", "--title", "Export to CSV")
    assert code == 0 and gitops.current_branch(initialized) == "masterwork/export-csv"
    m = package.load(initialized, "export-csv")
    assert (m.state, m.kind, m.screening) == ("draft", "feature", {"security-engineer": "pending", "privacy-engineer": "pending"})
    assert gitops.is_clean(initialized)


def test_first_package_carries_setup_and_never_touches_main(git_repo):
    before = gitops.rev(git_repo, "main")
    code, _ = run_mw(git_repo, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0 and gitops.rev(git_repo, "main") == before
    assert "masterwork/config.yaml" in gitops.run(git_repo, "ls-tree", "-r", "--name-only", "masterwork/adopt")
    assert package.load(git_repo, "adopt").base == "main"
    assert gitops.is_clean(git_repo)


def test_custom_base_branch(initialized):
    gitops.checkout(initialized, "develop", create_from="main"); gitops.checkout(initialized, "main")
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t", "--base", "develop")
    assert package.load(initialized, "x").base == "develop"
    assert gitops.run(initialized, "merge-base", "masterwork/x", "develop").strip() == gitops.rev(initialized, "develop")


def test_missing_base_refused(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t", "--base", "nope")[0] == 2


def test_adoption_gets_drafted_index(initialized):
    run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert (package.dir_for(initialized, "adopt") / "canon/index.md").exists()


def test_feature_has_no_drafted_index(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert not (package.dir_for(initialized, "x") / "canon").exists()


@pytest.mark.parametrize("slug", ["Export", "a b", "../x", "a/b", "", "-x", "x" * 50])
def test_unsafe_slug_refused(initialized, slug):
    code, out = run_mw(initialized, "package", "create", slug, "--kind", "feature", "--title", "t")
    assert code == 2 and "[a-z0-9]" in out and gitops.current_branch(initialized) == "main"
    assert gitops.run(initialized, "branch", "--list", "masterwork/*").strip() == ""
    assert gitops.is_clean(initialized)


def test_bad_kind_refused(initialized):
    assert run_mw(initialized, "package", "create", "x", "--kind", "epic", "--title", "t")[0] == 2


def test_dirty_tree_refused(initialized):
    (initialized / "wip.txt").write_text("x")
    code, out = run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert code == 2 and (initialized / "wip.txt").read_text() == "x" and gitops.current_branch(initialized) == "main"
    assert gitops.run(initialized, "branch", "--list", "masterwork/*").strip() == ""
    assert gitops.run(initialized, "status", "--porcelain").strip() == "?? wip.txt"


def test_duplicate_slug_refused(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    gitops.checkout(initialized, "main")
    assert run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")[0] == 2


def test_privacy_not_applicable_on_base_sets_screening_na(initialized):
    from masterwork import canon
    idx = initialized / "masterwork/canon/index.md"
    entries = canon.load_index(idx)
    canon.entry(entries, "PRIVACY.md").state = "not-applicable"
    canon.entry(entries, "PRIVACY.md").reason = "no personal data"
    canon.save_index(idx, entries)
    gitops.commit_paths(initialized, [idx], "test: privacy n/a")
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t")
    assert package.load(initialized, "x").screening == {"security-engineer": "pending", "privacy-engineer": "n/a"}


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
    assert keys[:14] == ["schema_version", "slug", "title", "kind", "state", "base", "owner", "brief", "amends",
                         "screening", "escalations", "approved_spec_sha256", "amended_after",
                         "tracker"]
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
    code, out = run_mw(initialized, "package", "status", "ghost")
    assert code == 1 and "ghost" in out


def test_resume_checks_out_package(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t"); gitops.checkout(initialized, "main")
    assert run_mw(initialized, "package", "resume", "x")[0] == 0 and gitops.current_branch(initialized) == "masterwork/x"


def test_resume_refuses_dirty_tree_and_missing_branch(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "t"); gitops.checkout(initialized, "main")
    assert run_mw(initialized, "package", "resume", "nope")[0] == 2
    (initialized / "wip.txt").write_text("x")
    assert run_mw(initialized, "package", "resume", "x")[0] == 2 and gitops.current_branch(initialized) == "main"


def test_status_lists_packages(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "Thing")
    code, out = run_mw(initialized, "package", "status")
    assert code == 0 and "x" in out and "draft" in out and "Thing" in out


def test_status_ignores_other_branches_and_shows_awaiting_merge(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "Thing")
    gitops.checkout(initialized, "other", create_from="main")
    gitops.checkout(initialized, "masterwork/done", create_from="main")
    (initialized / "note.txt").write_text("n", encoding="utf-8")
    gitops.commit_paths(initialized, [initialized / "note.txt"], "masterwork: prepare delivery of done")
    out = package.describe(initialized, None)
    assert "done  awaiting merge" in out and "x  draft  feature  Thing" in out and "other" not in out


def test_status_one_package(initialized):
    run_mw(initialized, "package", "create", "x", "--kind", "feature", "--title", "Thing")
    code, out = run_mw(initialized, "package", "status", "x")
    assert code == 0 and "state: draft" in out and "approvals: 0" in out and "security-engineer=pending" in out


@pytest.mark.parametrize("fixture", ["initialized", "git_repo"])
def test_failed_create_is_undone_and_retry_works(request, monkeypatch, fixture):
    from masterwork import GitError
    repo = request.getfixturevalue(fixture)
    before = gitops.rev(repo, "main")
    real = gitops.commit_paths
    monkeypatch.setattr(gitops, "commit_paths", lambda *a, **k: (_ for _ in ()).throw(GitError("hook failed")))
    code, out = run_mw(repo, "package", "create", "x", "--kind", "adoption", "--title", "t")
    assert code == 1 and "hook failed" in out
    assert gitops.current_branch(repo) == "main" and not gitops.branch_exists(repo, "masterwork/x")
    assert gitops.is_clean(repo) and gitops.rev(repo, "main") == before
    assert not (repo / "masterwork/packages/x").exists()
    monkeypatch.setattr(gitops, "commit_paths", real)
    assert run_mw(repo, "package", "create", "x", "--kind", "adoption", "--title", "t")[0] == 0
    assert gitops.current_branch(repo) == "masterwork/x" and gitops.is_clean(repo)
