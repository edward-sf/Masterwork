from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_mw
from masterwork import GuardError, approvals, canon, escalation, frontmatter, gitops, hooks, package, project, screening
from masterwork import state
from masterwork import deliver, yamlsub
from masterwork.project import paths

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
SLUG = "export-csv"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


def prompt(root, text):
    hooks.on_prompt({"hook_event_name": "UserPromptSubmit", "prompt": text, "cwd": str(root)})


def approve_delivery(root, slug):
    prompt(root, "/masterwork:approve-delivery %s" % slug)


def commit_all(root, message):
    gitops.run(root, "add", "-A")
    gitops.run(root, "commit", "-m", message)


def write_drafted_canon(root, slug, name, text):
    d = package.dir_for(root, slug) / "canon"
    d.mkdir(exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


def write_adr(root, slug, title="Use CSV for export", body="## Context\n\nWe need export.\n\n## Decision\n\nCSV.\n",
              supersedes=(), name=None, status="accepted"):
    d = package.dir_for(root, slug) / "adrs"
    d.mkdir(exist_ok=True)
    meta = {"title": title, "status": status, "supersedes": list(supersedes)}
    if title is None:
        del meta["title"]
    (d / (name or "draft-%d.md" % len(list(d.iterdir())))).write_text(frontmatter.join(meta, body), encoding="utf-8")


def _approve_to_approved(root, slug):
    state.advance(root, slug, "shaping")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, slug, r, "clear", "ok")
    prompt(root, "/masterwork:approve-package %s" % slug)
    state.advance(root, slug, "approved")


def _init(git_repo, delivery="pull-request", adr=None):
    project.scaffold(git_repo, "main")
    cfg = paths(git_repo).config
    data = yamlsub.load(cfg.read_text(), "config")
    data["delivery"] = delivery
    cfg.write_text(yamlsub.dump(data))
    if adr:
        (paths(git_repo).decisions / "0001-use-csv-for-export.md").write_text(adr, encoding="utf-8")
    gitops.commit_paths(git_repo, [git_repo / "masterwork", git_repo / ".gitignore"], "test: scaffold")
    code, out = run_mw(git_repo, "package", "create", SLUG, "--kind", "feature", "--title", "Export to CSV")
    assert code == 0, out
    _approve_to_approved(git_repo, SLUG)
    return git_repo


@pytest.fixture
def approved_feature(git_repo):
    return _init(git_repo)


@pytest.fixture
def approved_feature_merge_locally(git_repo):
    return _init(git_repo, delivery="merge-locally")


@pytest.fixture
def approved_feature_with_adr_0001(git_repo):
    old = frontmatter.join({"schema_version": 1, "title": "Use CSV for export", "status": "accepted",
                            "supersedes": []}, "# 0001. Use CSV for export\n")
    return _init(git_repo, adr=old)


def _shaped_adoption(git_repo):
    """An adoption package `adopt`, shaped and screened, ready for the package approval."""
    code, out = run_mw(git_repo, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    state.advance(git_repo, "adopt", "shaping")
    esc = escalation.open(git_repo, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "personal data?", [])
    prompt(git_repo, "/masterwork:resolve-escalation %s none" % esc.id)
    from masterwork import canonedit
    for e in canon.load_index(project.TEMPLATES / "canon" / "index.md"):
        if e.file == "DESIGN.md":
            canonedit.set_state(git_repo, "adopt", e.file, "not-applicable", reason="CLI, no graphical UI")
        elif e.file == "PRIVACY.md":
            canonedit.set_state(git_repo, "adopt", e.file, "not-applicable", reason="none",
                                escalation_id=esc.id)
        else:
            canonedit.set_state(git_repo, "adopt", e.file, "present")
    screening.record(git_repo, "adopt", "security-engineer", "clear", "ok")
    return git_repo


def _approve_adoption(root):
    prompt(root, "/masterwork:approve-package adopt")
    state.advance(root, "adopt", "approved")


@pytest.fixture
def approved_first_adoption(git_repo):
    root = _shaped_adoption(git_repo)
    _approve_adoption(root)
    return root


def _drafted_adoption(git_repo):
    """A shaped adoption with a committed canon draft and decision draft, not yet approved."""
    root = _shaped_adoption(git_repo)
    write_drafted_canon(root, "adopt", "PRODUCT.md", "# Product\nAs it is.\n")
    write_adr(root, "adopt", name="01-csv.md")
    commit_all(root, "drafts")
    return root


@pytest.fixture
def approved_adoption(git_repo):
    root = _drafted_adoption(git_repo)
    _approve_adoption(root)
    return root


def tree(root):
    return gitops.run(root, "ls-tree", "-r", "--name-only", "HEAD")


def test_deliver_prepares_branch_and_never_touches_base(approved_feature):
    root = approved_feature
    before = gitops.rev(root, "main")
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\nExport exists.\n")
    write_adr(root, SLUG, title="Use CSV for export", body="Context…")
    commit_all(root, "drafts")
    approve_delivery(root, SLUG)
    r = deliver.deliver(root, SLUG)
    assert (r.merged, gitops.rev(root, "main")) == (False, before)
    assert gitops.current_branch(root) == "masterwork/export-csv"
    assert "pull request" in r.next_steps and "squash" not in r.next_steps
    assert r.next_steps == "Push masterwork/export-csv, open a pull request into main, and merge it through your normal process."
    assert gitops.run(root, "log", "-1", "--format=%s").strip() == "masterwork: prepare delivery of export-csv"
    assert r.prepared_commit == gitops.rev(root, "HEAD")
    t = tree(root)
    assert "masterwork/canon/decisions/0001-use-csv-for-export.md" in t
    assert "masterwork/packages/export-csv/package.md" not in t
    assert "Export exists." in (root / "masterwork/canon/EXPERIENCE.md").read_text()
    assert (root / ".masterwork/archive/export-csv/approvals.md").exists()
    archived = package._parse((root / ".masterwork/archive/export-csv/package.md").read_text(), SLUG)
    assert archived.state == "delivered"
    assert gitops.is_clean(root)
    assert "awaiting merge" in package.describe(root, None)


def test_adr_has_roles_not_people(approved_feature):
    root = approved_feature
    write_adr(root, SLUG, title="Use CSV for export")
    commit_all(root, "d")
    approve_delivery(root, SLUG)
    deliver.deliver(root, SLUG)
    text = (root / "masterwork/canon/decisions/0001-use-csv-for-export.md").read_text()
    assert "deciders" not in text.lower() and "Test User" not in text
    meta, body = frontmatter.split(text, "adr")
    assert meta["title"] == "Use CSV for export" and meta["status"] == "accepted"
    assert "We need export." in body


def test_merge_locally_squashes_into_base(approved_feature_merge_locally):
    root = approved_feature_merge_locally
    approve_delivery(root, "export-csv")
    r = deliver.deliver(root, "export-csv")
    assert r.merged and gitops.current_branch(root) == "main"
    assert not gitops.branch_exists(root, "masterwork/export-csv")
    assert "approvals.md" not in gitops.run(root, "log", "-p", "main", "--", ".")
    assert len(gitops.run(root, "log", "--oneline", "%s^..%s" % (r.merge_commit, r.merge_commit)).splitlines()) == 1
    assert gitops.run(root, "log", "-1", "--format=%s").strip() == "masterwork: deliver export-csv — Export to CSV"
    assert gitops.is_clean(root)


def test_records_safe_under_merge_commit(approved_feature):
    root = approved_feature
    approve_delivery(root, "export-csv")
    deliver.deliver(root, "export-csv")
    gitops.checkout(root, "main")
    gitops.run(root, "merge", "--no-ff", "masterwork/export-csv", "-m", "merge")
    content_history = gitops.run(root, "log", "-p", "--format=", "main")
    assert gitops.run(root, "config", "user.name").strip() not in content_history


def test_supersedes_marks_old_adr(approved_feature_with_adr_0001):
    root = approved_feature_with_adr_0001
    write_adr(root, "export-csv", title="Use TSV", supersedes=["0001"])
    commit_all(root, "d")
    approve_delivery(root, "export-csv")
    deliver.deliver(root, "export-csv")
    meta, _ = frontmatter.split((root / "masterwork/canon/decisions/0001-use-csv-for-export.md").read_text(), "x")
    assert meta["status"] == "superseded by 0002"
    assert (root / "masterwork/canon/decisions/0002-use-tsv.md").is_file()


def test_deliver_requires_delivery_approval(approved_feature):
    with pytest.raises(GuardError, match="approve-delivery"):
        deliver.deliver(approved_feature, "export-csv")


def test_stale_delivery_approval_before_package_approval_refused(approved_feature):
    root = approved_feature
    approve_delivery(root, SLUG)  # A-002, after the package approval A-001
    state.amend(root, SLUG, "change")
    _approve_again(root)
    with pytest.raises(GuardError, match="approve-delivery"):
        deliver.deliver(root, SLUG)


def _approve_again(root):
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, SLUG, r, "clear", "ok")
    prompt(root, "/masterwork:approve-package %s" % SLUG)
    state.advance(root, SLUG, "approved")


def test_deliver_refuses_dirty_tree(approved_feature):
    approve_delivery(approved_feature, "export-csv")
    (approved_feature / "wip.txt").write_text("x")
    with pytest.raises(GuardError, match="uncommitted"):
        deliver.deliver(approved_feature, "export-csv")
    assert gitops.current_branch(approved_feature) == "masterwork/export-csv"
    assert (approved_feature / "wip.txt").exists()


def test_deliver_refuses_wrong_branch(approved_feature):
    approve_delivery(approved_feature, SLUG)
    gitops.checkout(approved_feature, "main")
    with pytest.raises(GuardError, match="resume-package"):
        deliver.deliver(approved_feature, SLUG)


def test_deliver_refuses_edited_spec(approved_feature):
    root = approved_feature
    f = package.dir_for(root, SLUG) / "spec.md"
    f.write_text("changed", encoding="utf-8")
    gitops.commit_paths(root, [f], "test: edit spec")
    approve_delivery(root, SLUG)
    with pytest.raises(GuardError, match="spec.md changed"):
        deliver.deliver(root, SLUG)


def test_deliver_refuses_open_escalation(approved_feature):
    root = approved_feature
    state.advance(root, SLUG, "in_production")
    m = package.load(root, SLUG)
    m.escalations.append(package.Escalation(id="E-001", klass="internal", roles=["visual-designer"],
                                            artifacts=[], question="q"))
    package.save(root, m)
    commit_all(root, "esc")
    approve_delivery(root, SLUG)
    with pytest.raises(GuardError, match="E-001"):
        deliver.deliver(root, SLUG)


def test_adr_without_title_refused_before_anything_is_written(approved_feature):
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\nExport exists.\n")
    write_adr(root, SLUG, title=None)
    commit_all(root, "drafts")
    approve_delivery(root, SLUG)
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="title"):
        deliver.deliver(root, SLUG)
    assert gitops.rev(root, "HEAD") == head and gitops.is_clean(root)
    assert not (root / "masterwork/canon/EXPERIENCE.md").exists()
    assert not (root / ".masterwork/archive/export-csv").exists()


def test_supersedes_unknown_adr_refused(approved_feature):
    root = approved_feature
    write_adr(root, SLUG, title="Use TSV", supersedes=["0007"])
    commit_all(root, "d")
    approve_delivery(root, SLUG)
    with pytest.raises(GuardError, match="0007"):
        deliver.deliver(root, SLUG)
    assert gitops.is_clean(root)


def test_failure_after_writing_restores_tree(approved_feature, monkeypatch):
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\n")
    commit_all(root, "drafts")
    approve_delivery(root, SLUG)
    head = gitops.rev(root, "HEAD")

    def boom(*a, **k):
        raise gitops.GitError("commit exploded")
    monkeypatch.setattr(gitops, "commit_paths", boom)
    with pytest.raises(gitops.GitError):
        deliver.deliver(root, SLUG)
    assert gitops.rev(root, "HEAD") == head and gitops.is_clean(root)
    assert not (root / "masterwork/canon/EXPERIENCE.md").exists()
    assert (package.dir_for(root, SLUG) / "package.md").exists()
    assert not (root / ".masterwork/archive/export-csv").exists()


def test_archive_never_overwrites(approved_feature):
    root = approved_feature
    (root / ".masterwork/archive/export-csv").mkdir(parents=True)
    (root / ".masterwork/archive/export-csv/keep.txt").write_text("old")
    approve_delivery(root, SLUG)
    deliver.deliver(root, SLUG)
    assert (root / ".masterwork/archive/export-csv/keep.txt").read_text() == "old"
    assert (root / ".masterwork/archive/export-csv-2/approvals.md").exists()


def test_archive_skipped_when_not_configured(git_repo):
    project.scaffold(git_repo, "main")
    cfg = paths(git_repo).config
    data = yamlsub.load(cfg.read_text(), "config")
    data["archive_delivered"] = False
    cfg.write_text(yamlsub.dump(data))
    gitops.commit_paths(git_repo, [git_repo / "masterwork", git_repo / ".gitignore"], "test: scaffold")
    run_mw(git_repo, "package", "create", SLUG, "--kind", "feature", "--title", "T")
    _approve_to_approved(git_repo, SLUG)
    approve_delivery(git_repo, SLUG)
    deliver.deliver(git_repo, SLUG)
    assert not (git_repo / ".masterwork/archive/export-csv").exists()


def test_internal_bugfix_delivers_without_frozen_spec(initialized):
    root = initialized
    code, out = run_mw(root, "package", "create", "fix-it", "--kind", "bugfix", "--title", "Fix it")
    assert code == 0, out
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, "fix-it", r, "clear", "ok")
    state.advance(root, "fix-it", "in_production")
    assert package.load(root, "fix-it").approved_spec_sha256 is None
    with pytest.raises(GuardError, match="approve-delivery"):
        deliver.deliver(root, "fix-it")
    approve_delivery(root, "fix-it")
    r = deliver.deliver(root, "fix-it")
    assert not r.merged and "masterwork/packages/fix-it/package.md" not in tree(root)


def test_first_adoption_delivers_scaffold_and_canon(approved_first_adoption):
    root = approved_first_adoption
    before = gitops.rev(root, "main")
    deliver.deliver(root, "adopt")
    assert gitops.rev(root, "main") == before
    t = tree(root)
    assert "masterwork/config.yaml" in t and "masterwork/packages/adopt/package.md" not in t
    assert canon.entry(canon.load_index(paths(root).index), "DESIGN.md").state == "not-applicable"


def test_abandon_requires_approval_then_deletes_branch(feature_pkg):
    with pytest.raises(GuardError, match="abandon-package"):
        deliver.abandon(feature_pkg, "export-csv")
    prompt(feature_pkg, "/masterwork:abandon-package export-csv")
    deliver.abandon(feature_pkg, "export-csv")
    assert not gitops.branch_exists(feature_pkg, "masterwork/export-csv")
    assert gitops.current_branch(feature_pkg) == "main"
    archived = package._parse((feature_pkg / ".masterwork/archive/export-csv/package.md").read_text(), SLUG)
    assert archived.state == "abandoned"


def test_abandon_checks_out_the_packages_base(initialized):
    root = initialized
    gitops.run(root, "branch", "release")
    code, out = run_mw(root, "package", "create", "x", "--kind", "feature", "--title", "X", "--base", "release")
    assert code == 0, out
    prompt(root, "/masterwork:abandon-package x")
    deliver.abandon(root, "x")
    assert gitops.current_branch(root) == "release"


def test_abandon_refuses_dirty_tree(feature_pkg):
    prompt(feature_pkg, "/masterwork:abandon-package export-csv")
    (feature_pkg / "wip.txt").write_text("x")
    with pytest.raises(GuardError, match="uncommitted"):
        deliver.abandon(feature_pkg, "export-csv")
    assert gitops.branch_exists(feature_pkg, "masterwork/export-csv") and (feature_pkg / "wip.txt").exists()


def test_cli_deliver_and_abandon(approved_feature):
    root = approved_feature
    code, out = run_mw(root, "package", "deliver", SLUG)
    assert code == 2 and out.startswith("refused: ") and "approve-delivery" in out
    approve_delivery(root, SLUG)
    code, out = run_mw(root, "package", "deliver", SLUG)
    assert code == 0 and "open a pull request into main" in out
    code, out = run_mw(root, "package", "abandon", "nope")
    assert code == 2 and out.startswith("refused: ")


def test_duplicate_adr_numbers_refused_before_any_write(approved_feature):
    root = approved_feature
    d = paths(root).decisions
    for name in ("0004-a.md", "0004-b.md"):
        (d / name).write_text(frontmatter.join({"title": name, "status": "accepted", "supersedes": []}, "x\n"))
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# E\n")
    commit_all(root, "dupes")
    approve_delivery(root, SLUG)
    with pytest.raises(GuardError, match="0004-a.md.*0004-b.md|renumber"):
        deliver.deliver(root, SLUG)
    assert gitops.is_clean(root) and not (root / "masterwork/canon/EXPERIENCE.md").exists()
    assert not (root / ".masterwork/archive/export-csv").exists()


def test_failed_base_commit_keeps_local_only_masterwork_data(git_repo, monkeypatch):
    root = git_repo
    code, out = run_mw(root, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")
    assert code == 0, out
    cfg = paths(root).config
    data = yamlsub.load(cfg.read_text(), "config")
    data["delivery"] = "merge-locally"
    cfg.write_text(yamlsub.dump(data))
    gitops.commit_paths(root, [cfg], "test: merge locally")
    state.advance(root, "adopt", "shaping")
    from masterwork import canonedit
    for e in canon.load_index(project.TEMPLATES / "canon" / "index.md"):
        if e.file in ("DESIGN.md", "PRIVACY.md"):
            continue
        canonedit.set_state(root, "adopt", e.file, "present")
    canonedit.set_state(root, "adopt", "DESIGN.md", "not-applicable", reason="CLI")
    esc = escalation.open(root, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "pd?", [])
    prompt(root, "/masterwork:resolve-escalation %s none" % esc.id)
    canonedit.set_state(root, "adopt", "PRIVACY.md", "not-applicable", reason="none", escalation_id=esc.id)
    screening.record(root, "adopt", "security-engineer", "clear", "ok")
    prompt(root, "/masterwork:approve-package adopt")
    state.advance(root, "adopt", "approved")
    brief = root / ".masterwork" / "briefs" / "B-0001-x.md"
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text("local only\n")
    before = gitops.rev(root, "main")
    real = gitops.run

    def run(r, *args):
        if args[:1] == ("commit",) and gitops.current_branch(r) == "main":
            raise gitops.GitError("pre-commit hook rejected")
        return real(r, *args)
    monkeypatch.setattr(gitops, "run", run)
    with pytest.raises(gitops.GitError):
        deliver.deliver(root, "adopt")
    monkeypatch.setattr(gitops, "run", real)
    assert brief.read_text() == "local only\n"
    assert gitops.rev(root, "main") == before
    assert gitops.current_branch(root) == "masterwork/adopt"


def test_feature_state_change_lands_at_delivery(approved_feature):
    from masterwork import canonedit
    root = approved_feature
    state.amend(root, SLUG, "design is not needed")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, SLUG, r, "clear", "ok")
    canonedit.set_state(root, SLUG, "DESIGN.md", "not-applicable", reason="no graphical UI")
    prompt(root, "/masterwork:approve-package %s" % SLUG)
    state.advance(root, SLUG, "approved")
    approve_delivery(root, SLUG)
    deliver.deliver(root, SLUG)
    entry = canon.entry(canon.load_index(paths(root).index), "DESIGN.md")
    assert (entry.state, entry.reason) == ("not-applicable", "no graphical UI")


# --- dangerous artifacts are rechecked at delivery (final review I3) ---

def _mark_not_applicable(root, index, name):
    entries = canon.load_index(index)
    entry = canon.entry(entries, name)
    entry.state, entry.reason = "not-applicable", "not needed"
    canon.save_index(index, entries)


def _assert_nothing_delivered(root, slug, head):
    assert gitops.rev(root, "HEAD") == head and gitops.is_clean(root)
    assert (package.dir_for(root, slug) / "package.md").exists()
    assert not (root / ".masterwork/archive" / slug).exists()


def test_deliver_refuses_a_drafted_removal_of_a_dangerous_artifact(approved_feature):
    root = approved_feature
    drafted = package.dir_for(root, SLUG) / "canon" / "index.md"
    drafted.parent.mkdir()
    drafted.write_text(paths(root).index.read_text(encoding="utf-8"), encoding="utf-8")
    _mark_not_applicable(root, drafted, "SECURITY.md")
    commit_all(root, "drafts")
    approve_delivery(root, SLUG)
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="SECURITY.md not applicable.*amend-package"):
        deliver.deliver(root, SLUG)
    _assert_nothing_delivered(root, SLUG, head)


def test_deliver_refuses_a_project_index_edited_after_approval(approved_feature):
    root = approved_feature
    approve_delivery(root, SLUG)
    _mark_not_applicable(root, paths(root).index, "PRIVACY.md")
    commit_all(root, "edit the project index")
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="PRIVACY.md not applicable"):
        deliver.deliver(root, SLUG)
    _assert_nothing_delivered(root, SLUG, head)


def test_deliver_refuses_a_removal_in_an_internal_bugfix(initialized):
    root = initialized
    assert run_mw(root, "package", "create", "fix-it", "--kind", "bugfix", "--title", "Fix it")[0] == 0
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, "fix-it", r, "clear", "ok")
    state.advance(root, "fix-it", "in_production")
    _mark_not_applicable(root, paths(root).index, "SECURITY.md")
    commit_all(root, "edit the project index")
    approve_delivery(root, "fix-it")
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="SECURITY.md not applicable"):
        deliver.deliver(root, "fix-it")
    _assert_nothing_delivered(root, "fix-it", head)


# --- delivery never follows a symbolic link (final review I6) ---

OUTSIDE = "outside the repository\n"


@pytest.fixture
def outside(tmp_path_factory):
    d = tmp_path_factory.mktemp("outside")
    (d / "PRODUCT.md").write_text(OUTSIDE, encoding="utf-8")
    (d / "01-x.md").write_text(frontmatter.join({"title": "Leaked", "status": "accepted", "supersedes": []},
                                                OUTSIDE), encoding="utf-8")
    return d


def _link(path, target):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target)


def _refused_as_symlink(root, name):
    commit_all(root, "links")
    approve_delivery(root, SLUG)
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="%s is a symbolic link" % name):
        deliver.deliver(root, SLUG)
    _assert_nothing_delivered(root, SLUG, head)


@pytest.mark.parametrize("link,target", [
    ("canon/PRODUCT.md", "PRODUCT.md"),
    ("adrs/01-x.md", "01-x.md"),
    ("canon", "."),
    ("adrs", "."),
])
def test_deliver_refuses_a_symlinked_draft(approved_feature, outside, link, target):
    root = approved_feature
    _link(package.dir_for(root, SLUG) / link, outside / target)
    _refused_as_symlink(root, "masterwork/packages/%s/%s" % (SLUG, link))
    assert OUTSIDE.strip() not in gitops.run(root, "log", "-p", "--all")  # only the link target is in git


def test_deliver_refuses_a_symlinked_canon_destination(approved_feature, outside):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    _link(paths(root).canon / "PRODUCT.md", outside / "PRODUCT.md")
    _refused_as_symlink(root, "masterwork/canon/PRODUCT.md")
    assert (outside / "PRODUCT.md").read_text(encoding="utf-8") == OUTSIDE


def test_deliver_refuses_a_dangling_symlinked_destination(approved_feature, outside):
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\n")
    _link(paths(root).canon / "EXPERIENCE.md", outside / "new.md")
    _refused_as_symlink(root, "masterwork/canon/EXPERIENCE.md")
    assert not (outside / "new.md").exists()


def test_deliver_refuses_a_symlinked_decisions_folder(approved_feature, outside):
    root = approved_feature
    write_adr(root, SLUG)
    gitops.run(root, "rm", "-r", "-q", "masterwork/canon/decisions")
    _link(paths(root).decisions, outside)
    before = sorted(f.name for f in outside.iterdir())
    commit_all(root, "links")
    approve_delivery(root, SLUG)
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="masterwork/canon/decisions is a symbolic link"):
        deliver.deliver(root, SLUG)
    _assert_nothing_delivered(root, SLUG, head)
    assert sorted(f.name for f in outside.iterdir()) == before


def test_deliver_refuses_to_supersede_a_symlinked_decision(approved_feature, outside):
    root = approved_feature
    _link(paths(root).decisions / "0001-old.md", outside / "01-x.md")
    write_adr(root, SLUG, title="Use TSV", supersedes=["0001"])
    before = (outside / "01-x.md").read_text(encoding="utf-8")
    _refused_as_symlink(root, "masterwork/canon/decisions/0001-old.md")
    assert (outside / "01-x.md").read_text(encoding="utf-8") == before


# --- the delivery approval covers exactly the drafts it was given for (final review I9) ---

@pytest.fixture
def approved_drafts(approved_feature):
    """An approved feature with a canon draft and a decision draft, and its delivery approved."""
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\nExport exists.\n")
    write_adr(root, SLUG, name="01-csv.md")
    commit_all(root, "drafts")
    approve_delivery(root, SLUG)
    return root


def _refused_as_changed(root, slug=SLUG):
    head = gitops.rev(root, "HEAD")
    with pytest.raises(GuardError, match="run /masterwork:approve-delivery again"):
        deliver.deliver(root, slug)
    _assert_nothing_delivered(root, slug, head)


@pytest.mark.parametrize("change", [
    lambda d: (d / "canon" / "SECURITY.md").write_text("# Added later\n", encoding="utf-8"),
    lambda d: (d / "canon" / "EXPERIENCE.md").write_text("# Experience\nChanged.\n", encoding="utf-8"),
    lambda d: (d / "canon" / "EXPERIENCE.md").unlink(),
    lambda d: (d / "canon" / "index.md").write_text("---\nschema_version: 1\nartifacts: []\n---\n", encoding="utf-8"),
    lambda d: (d / "adrs" / "01-csv.md").write_text(
        (d / "adrs" / "01-csv.md").read_text(encoding="utf-8") + "More.\n", encoding="utf-8"),
    lambda d: (d / "adrs" / "01-csv.md").rename(d / "adrs" / "02-csv.md"),
    lambda d: (d / "adrs" / "notes.txt").write_text("x\n", encoding="utf-8"),
], ids=["new-canon", "edited-canon", "removed-canon", "new-index", "edited-adr", "renamed-adr", "other-file"])
def test_deliver_refuses_drafts_changed_after_the_approval(approved_drafts, change):
    root = approved_drafts
    change(package.dir_for(root, SLUG))
    commit_all(root, "changed after approval")
    _refused_as_changed(root)


def test_approving_again_covers_the_changed_drafts(approved_drafts):
    root = approved_drafts
    write_drafted_canon(root, SLUG, "SECURITY.md", "# Added later\n")
    commit_all(root, "changed after approval")
    _refused_as_changed(root)
    approve_delivery(root, SLUG)
    deliver.deliver(root, SLUG)
    assert "Added later" in (paths(root).canon / "SECURITY.md").read_text(encoding="utf-8")


def test_committing_the_approved_drafts_afterwards_is_not_a_change(approved_feature):
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\n")
    approve_delivery(root, SLUG)  # approved while still uncommitted
    gitops.commit_paths(root, [package.dir_for(root, SLUG) / "canon"], "drafts")
    deliver.deliver(root, SLUG)
    assert (paths(root).canon / "EXPERIENCE.md").is_file()


def test_delivery_approval_without_a_content_hash_is_refused(approved_feature):
    root = approved_feature
    rec = approvals.append(root, SLUG, "delivery", "approved", "/masterwork:approve-delivery %s" % SLUG)
    assert rec.delivery_sha256 is None
    gitops.commit_paths(root, [package.dir_for(root, SLUG) / "approvals.md"], "test: old record")
    _refused_as_changed(root)


def test_internal_bugfix_delivery_approval_is_pinned_too(initialized):
    root = initialized
    assert run_mw(root, "package", "create", "fix-it", "--kind", "bugfix", "--title", "Fix it")[0] == 0
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, "fix-it", r, "clear", "ok")
    state.advance(root, "fix-it", "in_production")
    approve_delivery(root, "fix-it")
    write_drafted_canon(root, "fix-it", "ARCHITECTURE.md", "# Added later\n")
    commit_all(root, "changed after approval")
    _refused_as_changed(root, "fix-it")


def test_only_the_delivery_record_holds_the_content_hash(approved_drafts):
    records = {r.gate: r for r in approvals.read(approved_drafts, SLUG)}
    assert records["package"].delivery_sha256 is None
    assert records["delivery"].delivery_sha256 == package.delivery_sha256(approved_drafts, SLUG)
    assert len(records["delivery"].delivery_sha256) == 64


def test_delivery_hash_treats_a_missing_folder_as_empty(feature_pkg):
    empty = package.delivery_sha256(feature_pkg, SLUG)
    for name in ("canon", "adrs"):
        (package.dir_for(feature_pkg, SLUG) / name).mkdir()
    assert package.delivery_sha256(feature_pkg, SLUG) == empty


def test_delivery_hash_depends_on_names_and_bytes_only_inside_the_two_folders(feature_pkg):
    pdir = package.dir_for(feature_pkg, SLUG)
    seen = [package.delivery_sha256(feature_pkg, SLUG)]
    (pdir / "spec.md").write_text("other spec\n", encoding="utf-8")
    assert package.delivery_sha256(feature_pkg, SLUG) == seen[0]
    for folder, name, data in (("canon", "a.md", b"x"), ("adrs", "a.md", b"x"), ("canon", "a.mdx", b""),
                               ("canon", "a.md", b"x\r\n")):
        for old in ("canon", "adrs"):
            if (pdir / old).is_dir():
                for f in (pdir / old).iterdir():
                    f.unlink()
        (pdir / folder).mkdir(exist_ok=True)
        (pdir / folder / name).write_bytes(data)
        seen.append(package.delivery_sha256(feature_pkg, SLUG))
    assert len(set(seen)) == len(seen)


def test_delivery_hash_never_follows_symlinks(feature_pkg, outside):
    pdir = package.dir_for(feature_pkg, SLUG)
    (pdir / "canon").mkdir()
    (pdir / "canon" / "PRODUCT.md").symlink_to(outside / "PRODUCT.md")
    (pdir / "adrs").symlink_to(outside)
    first = package.delivery_sha256(feature_pkg, SLUG)
    (outside / "PRODUCT.md").write_text("changed outside\n", encoding="utf-8")
    (outside / "new.md").write_text("new outside\n", encoding="utf-8")
    assert package.delivery_sha256(feature_pkg, SLUG) == first
    (pdir / "canon" / "PRODUCT.md").unlink()
    (pdir / "canon" / "PRODUCT.md").symlink_to(outside / "new.md")
    assert package.delivery_sha256(feature_pkg, SLUG) != first


# --- an adoption's package approval covers exactly the drafts it was given for ---

def _adoption_refused(root):
    head = gitops.rev(root, "HEAD")
    expected = (r"package approval A-\d{3} does not cover the package's canon/ and adrs/ drafts.*review them"
                r".*/masterwork:approve-package again")
    with pytest.raises(GuardError, match=expected):
        deliver.deliver(root, "adopt")
    _assert_nothing_delivered(root, "adopt", head)
    assert not (paths(root).canon / "PRODUCT.md").exists()
    assert not list(paths(root).decisions.glob("*.md"))


def test_adoption_with_unchanged_drafts_delivers(approved_adoption):
    root = approved_adoption
    deliver.deliver(root, "adopt")
    assert "As it is." in (paths(root).canon / "PRODUCT.md").read_text(encoding="utf-8")
    assert (paths(root).decisions / "0001-use-csv-for-export.md").is_file()


def _append(path, text):
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


@pytest.mark.parametrize("change", [
    lambda d: _append(d / "canon" / "PRODUCT.md", "Changed.\n"),
    lambda d: (d / "canon" / "EXPERIENCE.md").write_text("# Added later\n", encoding="utf-8"),
    lambda d: (d / "canon" / "PRODUCT.md").unlink(),
    lambda d: _append(d / "adrs" / "01-csv.md", "More.\n"),
    lambda d: (d / "adrs" / "02-tsv.md").write_text(
        frontmatter.join({"title": "Use TSV", "status": "accepted", "supersedes": []}, "Added later.\n"),
        encoding="utf-8"),
], ids=["edited-canon", "added-canon", "removed-canon", "edited-adr", "added-adr"])
def test_adoption_refuses_drafts_changed_after_the_package_approval(approved_adoption, change):
    root = approved_adoption
    change(package.dir_for(root, "adopt"))
    commit_all(root, "changed after approval")
    _adoption_refused(root)


def test_adoption_package_approval_without_a_drafts_hash_is_refused(approved_adoption):
    root = approved_adoption
    rec = approvals.append(root, "adopt", "package", "approved", "/masterwork:approve-package adopt",
                           spec_sha256=package.spec_sha256(root, "adopt"))
    assert rec.delivery_sha256 is None
    gitops.commit_paths(root, [package.dir_for(root, "adopt") / "approvals.md"], "test: old record")
    _adoption_refused(root)


def test_a_delivery_approval_does_not_stand_in_for_an_adoptions_package_approval(approved_adoption):
    root = approved_adoption
    _append(package.dir_for(root, "adopt") / "canon" / "PRODUCT.md", "Changed.\n")
    commit_all(root, "changed after approval")
    approve_delivery(root, "adopt")
    _adoption_refused(root)


def test_merge_locally_keeps_changed_adoption_drafts_off_the_base_branch(git_repo):
    root = _drafted_adoption(git_repo)
    cfg = paths(root).config
    data = yamlsub.load(cfg.read_text(), "config")
    data["delivery"] = "merge-locally"
    cfg.write_text(yamlsub.dump(data))
    gitops.commit_paths(root, [cfg], "test: merge locally")
    _approve_adoption(root)
    _append(package.dir_for(root, "adopt") / "canon" / "PRODUCT.md", "Changed.\n")
    commit_all(root, "changed after approval")
    base = gitops.rev(root, "main")
    _adoption_refused(root)
    assert gitops.rev(root, "main") == base
    assert gitops.current_branch(root) == "masterwork/adopt"


@pytest.mark.parametrize("reached", ["approved", "in_production"])
def test_an_adoption_approved_again_delivers_the_changed_drafts(approved_adoption, reached):
    root = approved_adoption
    if reached == "in_production":
        state.advance(root, "adopt", reached)
    _append(package.dir_for(root, "adopt") / "canon" / "PRODUCT.md", "Changed.\n")
    commit_all(root, "changed after approval")
    code, out = run_mw(root, "package", "deliver", "adopt")
    assert code == 2 and "/masterwork:approve-package again" in out
    prompt(root, "/masterwork:approve-package adopt")
    code, out = run_mw(root, "package", "advance", "adopt", "approved")
    assert code == 2 and "cannot move package adopt from %s to approved" % reached in out
    assert "mw package deliver adopt" in out  # the refusal leads on instead of dead-ending
    code, out = run_mw(root, "package", "deliver", "adopt")
    assert code == 0 and "open a pull request into main" in out, out
    assert "Changed." in (paths(root).canon / "PRODUCT.md").read_text(encoding="utf-8")


def test_other_kinds_get_no_delivery_hint_when_already_approved(approved_feature):
    assert run_mw(approved_feature, "package", "advance", SLUG, "approved") == (
        2, "refused: cannot move package export-csv from approved to approved; allowed next: in_production\n")


def test_an_unapproved_adoption_gets_no_delivery_hint(initialized):
    assert run_mw(initialized, "package", "create", "adopt", "--kind", "adoption", "--title", "Adopt")[0] == 0
    code, out = run_mw(initialized, "package", "advance", "adopt", "approved")
    assert code == 2 and "package deliver" not in out


# --- a typed deliver-package is the delivery approval when there is nothing new to approve ---

def typed(root, text):
    return hooks.on_prompt({"hook_event_name": "UserPromptSubmit", "prompt": text, "cwd": str(root)})


@pytest.mark.parametrize("command", ["/masterwork:deliver-package", "/masterwork:deliver-package export-csv"])
def test_typed_deliver_package_delivers_a_package_with_no_drafts(approved_feature, command):
    out = typed(approved_feature, command)
    rec = approvals.read(approved_feature, SLUG)[-1]
    assert (rec.gate, rec.decision, rec.command) == ("delivery", "approved", command)
    assert rec.delivery_sha256 == package.delivery_sha256(approved_feature, SLUG)
    assert "recorded approval %s (delivery) for %s" % (rec.id, SLUG) in out["hookSpecificOutput"]["additionalContext"]
    assert run_mw(approved_feature, "package", "deliver", SLUG)[0] == 0


def test_typed_deliver_package_delivers_a_package_in_production(approved_feature):
    state.advance(approved_feature, SLUG, "in_production")
    typed(approved_feature, "/masterwork:deliver-package")
    assert approvals.read(approved_feature, SLUG)[-1].gate == "delivery"
    assert run_mw(approved_feature, "package", "deliver", SLUG)[0] == 0


def test_typed_deliver_package_merges_locally(approved_feature_merge_locally):
    root = approved_feature_merge_locally
    typed(root, "/masterwork:deliver-package")
    assert run_mw(root, "package", "deliver", SLUG)[0] == 0
    assert gitops.current_branch(root) == "main"
    assert not gitops.branch_exists(root, "masterwork/export-csv")
    assert "approvals.md" not in gitops.run(root, "log", "-p", "main", "--", ".")
    assert gitops.run(root, "log", "-1", "--format=%s").strip() == "masterwork: deliver export-csv — Export to CSV"
    assert gitops.is_clean(root)


@pytest.mark.parametrize("folder", ["adrs", "canon"])
def test_a_draft_written_after_the_typed_command_needs_approve_delivery(approved_feature, folder):
    root = approved_feature
    typed(root, "/masterwork:deliver-package")
    assert approvals.read(root, SLUG)[-1].gate == "delivery"  # the typed command was recorded
    if folder == "adrs":
        write_adr(root, SLUG, name="01-use-csv.md")
    else:
        write_drafted_canon(root, SLUG, "ARCHITECTURE.md", "# Added later\n")
    commit_all(root, "drafts after the typed command")
    head = gitops.rev(root, "HEAD")
    code, out = run_mw(root, "package", "deliver", SLUG)
    assert code == 2 and "/masterwork:approve-delivery" in out
    assert gitops.rev(root, "HEAD") == head
    approve_delivery(root, SLUG)
    assert run_mw(root, "package", "deliver", SLUG)[0] == 0


def test_a_delivery_after_a_second_package_approval_needs_a_new_typed_command(approved_feature):
    root = approved_feature
    typed(root, "/masterwork:deliver-package")
    state.amend(root, SLUG, "scope grew")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, SLUG, r, "clear", "ok")
    prompt(root, "/masterwork:approve-package")
    state.advance(root, SLUG, "approved")
    code, out = run_mw(root, "package", "deliver", SLUG)
    assert code == 2 and "/masterwork:approve-delivery" in out
    typed(root, "/masterwork:deliver-package")
    assert run_mw(root, "package", "deliver", SLUG)[0] == 0


@pytest.mark.parametrize("approved_first", [False, True])
def test_refusals_name_the_approval_commands_without_a_package_name(approved_feature, approved_first):
    root = approved_feature
    if approved_first:
        approve_delivery(root, SLUG)
        prompt(root, "/masterwork:approve-package")  # a newer package approval: delivery must be approved again
    code, out = run_mw(root, "package", "deliver", SLUG)
    assert code == 2 and "run /masterwork:approve-delivery" in out
    assert "approve-delivery %s" % SLUG not in out

