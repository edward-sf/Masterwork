"""Finishing and abandonment: write the drafts as uncommitted files, archive the package, never touch git."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from conftest import git, git_state, run_mw, save_index
from masterwork import (GuardError, MasterworkError, briefs, canon, canonedit, drafts, escalation, finish,
                        frontmatter, package, project, screening, state, yamlsub)
from masterwork.project import paths

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
SLUG = "export-csv"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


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


def _create(root, slug=SLUG, kind="feature", *extra):
    code, out = run_mw(root, "package", "create", slug, "--kind", kind, "--title", "Export to CSV", *extra)
    assert code == 0, out


def _approve_to_approved(root, slug=SLUG):
    state.advance(root, slug, "shaping")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, slug, r, "clear", "ok")
    state.advance(root, slug, "approved")


@pytest.fixture
def approved_feature(feature_pkg):
    _approve_to_approved(feature_pkg)
    return feature_pkg


@pytest.fixture
def fresh_feature(git_repo):
    """An approved feature in a project that has never finished a package: no masterwork/config.yaml."""
    _create(git_repo)
    _approve_to_approved(git_repo)
    return git_repo


def _shaped_adoption(root):
    """An adoption package `adopt`, shaped and screened, ready for approval."""
    _create(root, "adopt", "adoption")
    state.advance(root, "adopt", "shaping")
    esc = escalation.open(root, "adopt", ["privacy-engineer"], ["canon:PRIVACY.md"], "personal data?", [])
    escalation.resolve(root, "adopt", esc.id, "none")
    for e in canon.load_index(project.TEMPLATES / "canon" / "index.md"):
        if e.file == "DESIGN.md":
            canonedit.set_state(root, "adopt", e.file, "not-applicable", reason="CLI, no graphical UI")
        elif e.file == "PRIVACY.md":
            canonedit.set_state(root, "adopt", e.file, "not-applicable", reason="none", escalation_id=esc.id)
        else:
            canonedit.set_state(root, "adopt", e.file, "present")
    screening.record(root, "adopt", "security-engineer", "clear", "ok")
    return root


def files_under_masterwork(root):
    """{relative path: bytes} for every project document and setting."""
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in sorted(paths(root).mw.rglob("*"))
            if f.is_file()}


def assert_still_open(root, slug=SLUG):
    assert package.load(root, slug).state == "approved"
    assert not (paths(root).archive / slug).exists()


def archived(root, name=SLUG, slug=SLUG):
    """The archived record in folder `name`; its slug stays the package's own, whatever the folder is called."""
    return package._parse((paths(root).archive / name / "package.md").read_text(encoding="utf-8"), slug)


# --- finishing ---

def test_finish_writes_uncommitted_files_and_archives_the_package(approved_feature):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\nExport exists.\n")
    write_adr(root, SLUG)
    before = git_state(root)
    result = finish.finish(root, SLUG)
    wanted = ["masterwork/canon/PRODUCT.md", "masterwork/canon/decisions/0001-use-csv-for-export.md"]
    assert [p.relative_to(root).as_posix() for p in result.written] == wanted
    assert "Export exists." in (root / wanted[0]).read_text(encoding="utf-8")
    status = git(root, "status", "--porcelain", "--untracked-files=all").splitlines()
    assert all(any(line.endswith(name) and line[:2] in ("??", " M") for line in status) for name in wanted), status
    assert git_state(root) == before
    assert not package.dir_for(root, SLUG).exists()
    assert result.archive == paths(root).archive / SLUG and archived(root).state == "finished"


def test_finish_works_outside_a_git_repository(tmp_path):
    _create(tmp_path)
    _approve_to_approved(tmp_path)
    write_drafted_canon(tmp_path, SLUG, "PRODUCT.md", "# Product\n")
    code, out = run_mw(tmp_path, "package", "finish", SLUG)
    assert code == 0, out
    assert (paths(tmp_path).canon / "PRODUCT.md").is_file() and archived(tmp_path).state == "finished"
    assert not (tmp_path / ".git").exists()


@pytest.mark.parametrize("drafted", [False, True])
def test_first_finish_writes_the_config_and_index(fresh_feature, drafted):
    root = fresh_feature
    assert not paths(root).config.exists()
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    expected = (project.TEMPLATES / "canon" / "index.md").read_text(encoding="utf-8")
    if drafted:
        index = package.dir_for(root, SLUG) / "canon" / "index.md"
        index.write_text(expected, encoding="utf-8")
        entries = canon.load_index(index)
        canon.entry(entries, "PRODUCT.md").state = "present"
        save_index(index, entries)
        expected = index.read_text(encoding="utf-8")
    result = finish.finish(root, SLUG)
    assert yamlsub.load(paths(root).config.read_text(encoding="utf-8"), "config") == {"schema_version": 1}
    assert paths(root).index.read_text(encoding="utf-8") == expected
    assert paths(root).decisions.is_dir()
    assert [p.relative_to(root).as_posix() for p in result.written] == [
        "masterwork/config.yaml", "masterwork/canon/index.md", "masterwork/canon/PRODUCT.md"]


def test_first_finish_keeps_an_index_the_user_already_has(fresh_feature):
    root = fresh_feature
    mine = (project.TEMPLATES / "canon" / "index.md").read_bytes() + b"\nMy own notes.\n"
    paths(root).index.parent.mkdir(parents=True)
    paths(root).index.write_bytes(mine)
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    result = finish.finish(root, SLUG)
    assert paths(root).index.read_bytes() == mine
    assert paths(root).config.is_file() and paths(root).index not in result.written


def test_finish_with_no_drafts_only_archives(fresh_feature):
    root = fresh_feature
    code, out = run_mw(root, "package", "finish", SLUG)
    assert code == 0 and "Nothing to write" in out, out
    assert files_under_masterwork(root) == {}
    assert archived(root).state == "finished" and not package.dir_for(root, SLUG).exists()


def test_finish_refuses_unless_approved_with_an_unchanged_spec_and_no_open_card(feature_pkg):
    root = feature_pkg
    before = files_under_masterwork(root)
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    state.advance(root, SLUG, "shaping")
    with pytest.raises(GuardError, match="is shaping, and only an approved package can be finished. mw package status export-csv shows where"):
        finish.finish(root, SLUG)
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, SLUG, r, "clear", "ok")
    state.advance(root, SLUG, "approved")
    spec = package.dir_for(root, SLUG) / "spec.md"
    approved_text = spec.read_text(encoding="utf-8")
    spec.write_text("changed", encoding="utf-8")
    with pytest.raises(GuardError, match="spec.md changed"):
        finish.finish(root, SLUG)
    spec.write_text(approved_text, encoding="utf-8")
    m = package.load(root, SLUG)
    m.escalations.append(package.Escalation(id="E-001", klass="internal", roles=["visual-designer"],
                                            artifacts=[], question="q"))
    package.save(root, m)
    with pytest.raises(GuardError, match="E-001"):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == before
    assert_still_open(root)


def _failing_write(monkeypatch, destination):
    """Make writing `destination` leave half a file behind and raise."""
    real = Path.write_text

    def write_text(self, data, *args, **kwargs):
        if self == destination:
            real(self, "half", *args, **kwargs)
            raise OSError("disk is full")
        return real(self, data, *args, **kwargs)
    monkeypatch.setattr(Path, "write_text", write_text)


def test_a_failed_write_puts_every_file_back_and_keeps_the_package_open(approved_feature, monkeypatch):
    root = approved_feature
    (paths(root).canon / "PRODUCT.md").write_bytes(b"old product\r\n")
    canonedit.record_baseline(root, SLUG, "PRODUCT.md")
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    write_drafted_canon(root, SLUG, "SECURITY.md", "# Security\n")
    before = files_under_masterwork(root)
    _failing_write(monkeypatch, paths(root).canon / "SECURITY.md")
    with pytest.raises(OSError, match="disk is full"):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == before
    assert (paths(root).canon / "PRODUCT.md").read_bytes() == b"old product\r\n"
    assert not (paths(root).canon / "SECURITY.md").exists()
    assert_still_open(root)
    monkeypatch.undo()
    finish.finish(root, SLUG)  # asking again works
    assert (paths(root).canon / "SECURITY.md").is_file()


def test_a_failed_first_finish_leaves_no_config(fresh_feature, monkeypatch):
    root = fresh_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    _failing_write(monkeypatch, paths(root).canon / "PRODUCT.md")
    with pytest.raises(OSError):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == {}
    assert_still_open(root)


def test_a_failed_archive_puts_every_file_back(approved_feature, monkeypatch):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    before = files_under_masterwork(root)

    def rename(*args):
        raise OSError("cannot move")
    monkeypatch.setattr(os, "rename", rename)  # the archive moves the package folder with one rename
    with pytest.raises(OSError, match="cannot move"):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == before
    assert_still_open(root)


def test_a_failed_state_change_in_the_archive_leaves_the_package_readable(approved_feature, monkeypatch):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    before = files_under_masterwork(root)
    manifest = (package.dir_for(root, SLUG) / "package.md").read_bytes()
    archived_manifest, real, calls = paths(root).archive / SLUG / "package.md", project.write_own, []

    def write_own(root_, path, data):
        calls.append(path)
        if path == archived_manifest and len(calls) == 1:
            raise project.Unwritable("failed", path)
        return real(root_, path, data)
    monkeypatch.setattr(project, "write_own", write_own)
    with pytest.raises(GuardError, match=r"^mw could not write \.masterwork/archive/%s/package\.md\. " % SLUG):
        finish.finish(root, SLUG)
    assert (package.dir_for(root, SLUG) / "package.md").read_bytes() == manifest
    assert files_under_masterwork(root) == before
    assert_still_open(root)


def test_a_file_that_cannot_be_put_back_is_named(approved_feature, monkeypatch):
    root = approved_feature
    (paths(root).canon / "PRODUCT.md").write_bytes(b"old product\n")
    canonedit.record_baseline(root, SLUG, "PRODUCT.md")
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    _failing_write(monkeypatch, paths(root).canon / "PRODUCT.md")

    def write_bytes(self, data):
        raise OSError("still full")
    monkeypatch.setattr(Path, "write_bytes", write_bytes)
    with pytest.raises(MasterworkError, match="could not be put back: masterwork/canon/PRODUCT.md"):
        finish.finish(root, SLUG)
    assert_still_open(root)


def test_a_failed_finish_names_only_the_files_it_could_not_put_back(approved_feature, monkeypatch):
    root = approved_feature
    (paths(root).canon / "PRODUCT.md").write_bytes(b"old product\n")
    canonedit.record_baseline(root, SLUG, "PRODUCT.md")
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    real = Path.write_text

    def write_text(self, data, *args, **kwargs):
        if self == paths(root).canon / "PRODUCT.md":
            real(self, "half", *args, **kwargs)
            raise OSError(28, "zzmarkerzz", str(self))
        return real(self, data, *args, **kwargs)
    monkeypatch.setattr(Path, "write_text", write_text)

    def write_bytes(self, data):
        raise OSError("zzmarkerzz still full")
    monkeypatch.setattr(Path, "write_bytes", write_bytes)
    code, out = run_mw(root, "package", "finish", SLUG)
    assert (code, out) == (1, "error: finishing failed, and these files could not be put back: "
                              "masterwork/canon/PRODUCT.md. Look at each one and put it back as it was, then run mw "
                              "package status %s to see where the package stands.\n" % SLUG)
    assert_still_open(root)


def test_adr_has_roles_not_people(approved_feature):
    root = approved_feature
    write_adr(root, SLUG, title="Use CSV for export")
    finish.finish(root, SLUG)
    text = (root / "masterwork/canon/decisions/0001-use-csv-for-export.md").read_text(encoding="utf-8")
    assert "deciders" not in text.lower() and "Test User" not in text
    meta, body = frontmatter.split(text, "adr")
    assert meta["title"] == "Use CSV for export" and meta["status"] == "accepted"
    assert "We need export." in body


def test_supersedes_marks_old_adr(approved_feature):
    root = approved_feature
    old = frontmatter.join({"schema_version": 1, "title": "Use CSV for export", "status": "accepted",
                            "supersedes": []}, "# 0001. Use CSV for export\n")
    (paths(root).decisions / "0001-use-csv-for-export.md").write_text(old, encoding="utf-8")
    write_adr(root, SLUG, title="Use TSV", supersedes=["0001"])
    result = finish.finish(root, SLUG)
    meta, _ = frontmatter.split((root / "masterwork/canon/decisions/0001-use-csv-for-export.md").read_text(), "x")
    assert meta["status"] == "superseded by 0002"
    assert (root / "masterwork/canon/decisions/0002-use-tsv.md").is_file()
    assert sorted(p.name for p in result.written) == ["0001-use-csv-for-export.md", "0002-use-tsv.md"]


def test_adr_without_title_refused_before_anything_is_written(fresh_feature):
    root = fresh_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\nExport exists.\n")
    write_adr(root, SLUG, title=None)
    with pytest.raises(GuardError, match="title"):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == {}
    assert_still_open(root)


def test_supersedes_unknown_adr_refused(approved_feature):
    root = approved_feature
    write_adr(root, SLUG, title="Use TSV", supersedes=["0007"])
    with pytest.raises(GuardError, match="0007"):
        finish.finish(root, SLUG)
    assert_still_open(root)


def test_duplicate_adr_numbers_refused_before_any_write(approved_feature):
    root = approved_feature
    for name in ("0004-a.md", "0004-b.md"):
        (paths(root).decisions / name).write_text(
            frontmatter.join({"title": name, "status": "accepted", "supersedes": []}, "x\n"), encoding="utf-8")
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# E\n")
    with pytest.raises(GuardError, match="renumber one of them, then ask to finish again"):
        finish.finish(root, SLUG)
    assert not (paths(root).canon / "EXPERIENCE.md").exists()
    assert_still_open(root)


def test_archive_never_overwrites(approved_feature):
    root = approved_feature
    (paths(root).archive / SLUG).mkdir(parents=True)
    (paths(root).archive / SLUG / "keep.txt").write_text("old", encoding="utf-8")
    result = finish.finish(root, SLUG)
    assert (paths(root).archive / SLUG / "keep.txt").read_text(encoding="utf-8") == "old"
    assert result.archive == paths(root).archive / "export-csv-2"
    assert archived(root, "export-csv-2").state == "finished"


def test_first_adoption_finishes_with_scaffold_and_canon(git_repo):
    root = _shaped_adoption(git_repo)
    state.advance(root, "adopt", "approved")
    assert not paths(root).config.exists()
    finish.finish(root, "adopt")
    assert paths(root).config.is_file() and not package.dir_for(root, "adopt").exists()
    assert canon.entry(canon.load_index(paths(root).index), "DESIGN.md").state == "not-applicable"


def test_adoption_drafts_are_finished(git_repo):
    root = _shaped_adoption(git_repo)
    write_drafted_canon(root, "adopt", "PRODUCT.md", "# Product\nAs it is.\n")
    write_adr(root, "adopt", name="01-csv.md")
    state.advance(root, "adopt", "approved")
    finish.finish(root, "adopt")
    assert "As it is." in (paths(root).canon / "PRODUCT.md").read_text(encoding="utf-8")
    assert (paths(root).decisions / "0001-use-csv-for-export.md").is_file()


def test_cli_finish_lists_each_file_and_says_it_is_uncommitted(approved_feature):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    write_adr(root, SLUG)
    code, out = run_mw(root, "package", "finish", SLUG)
    assert code == 0 and out.startswith("finished package export-csv."), out
    assert "not committed" in out
    assert out.splitlines()[-2:] == ["  masterwork/canon/PRODUCT.md",
                                     "  masterwork/canon/decisions/0001-use-csv-for-export.md"]


def test_feature_state_change_lands_at_finish(approved_feature):
    root = approved_feature
    state.amend(root, SLUG, "design is not needed")
    for r in ("security-engineer", "privacy-engineer"):
        screening.record(root, SLUG, r, "clear", "ok")
    canonedit.set_state(root, SLUG, "DESIGN.md", "not-applicable", reason="no graphical UI")
    assert canon.entry(canon.load_index(paths(root).index), "DESIGN.md").state == "undecided"
    state.advance(root, SLUG, "approved")
    finish.finish(root, SLUG)
    entry = canon.entry(canon.load_index(paths(root).index), "DESIGN.md")
    assert (entry.state, entry.reason) == ("not-applicable", "no graphical UI")


# --- dangerous artifacts are rechecked at finish ---

def test_finish_refuses_a_drafted_removal_of_a_dangerous_artifact(approved_feature):
    root = approved_feature
    drafted = package.dir_for(root, SLUG) / "canon" / "index.md"
    drafted.parent.mkdir()
    drafted.write_text(paths(root).index.read_text(encoding="utf-8"), encoding="utf-8")
    entries = canon.load_index(drafted)
    entry = canon.entry(entries, "SECURITY.md")
    entry.state, entry.reason = "not-applicable", "not needed"
    save_index(drafted, entries)
    before = files_under_masterwork(root)
    with pytest.raises(GuardError, match="SECURITY.md not applicable.*mw package amend"):
        finish.finish(root, SLUG)
    assert files_under_masterwork(root) == before
    assert_still_open(root)


# --- finishing never silently overwrites a change it did not make ---

CHANGED = ("masterwork/canon/%s changed since this package's draft of it was started. Have its owning Role redo "
           "the draft on top of the current document, show the human, then run mw canon baseline %s %s")


def _document(root, name, text="# As it was\n"):
    doc = paths(root).canon / name
    doc.write_text(text, encoding="utf-8")
    return doc


def _declared_draft(root, name="PRODUCT.md", slug=SLUG, section="goals"):
    canonedit.declare_amendment(root, slug, "canon:%s#%s" % (name, section))
    write_drafted_canon(root, slug, name, "# Drafted by %s\n" % slug)


def _refused_as_changed(root, *names, slug=SLUG):
    before = files_under_masterwork(root)
    expected = "; ".join(CHANGED % (n, slug, n) for n in names)
    assert run_mw(root, "package", "finish", slug) == (2, "refused: %s\n" % expected)
    assert files_under_masterwork(root) == before
    assert_still_open(root, slug)


def test_finish_refuses_a_document_changed_since_the_draft_started(feature_pkg):
    root = feature_pkg
    doc = _document(root, "PRODUCT.md")
    _declared_draft(root)
    write_adr(root, SLUG)
    _approve_to_approved(root)
    doc.write_text(doc.read_text(encoding="utf-8") + "the user's own line\n", encoding="utf-8")
    _refused_as_changed(root, "PRODUCT.md")
    assert not any(paths(root).decisions.iterdir())


@pytest.mark.parametrize("since", ["created", "deleted"])
def test_finish_refuses_a_document_created_or_deleted_since(feature_pkg, since):
    root = feature_pkg
    if since == "deleted":
        _document(root, "PRODUCT.md")
    _declared_draft(root)
    _approve_to_approved(root)
    if since == "created":
        _document(root, "PRODUCT.md", "# Made meanwhile\n")
    else:
        (paths(root).canon / "PRODUCT.md").unlink()
    _refused_as_changed(root, "PRODUCT.md")


def test_finish_names_every_changed_document_in_one_refusal(feature_pkg):
    root = feature_pkg
    for name in ("ARCHITECTURE.md", "PRODUCT.md"):
        _declared_draft(root, name)
    _approve_to_approved(root)
    for name in ("ARCHITECTURE.md", "PRODUCT.md"):
        _document(root, name)
    _refused_as_changed(root, "ARCHITECTURE.md", "PRODUCT.md")


def test_second_package_to_finish_is_stopped_by_the_first(initialized):
    """Both are approved before either drafts: a drafted document counts as touched whole, so two drafts of one
    document would stop the second approval. Drafted after approval, finishing still stops the second."""
    root = initialized
    _document(root, "PRODUCT.md")
    for slug, section in (("one", "goals"), ("two", "success")):
        _create(root, slug)
        canonedit.declare_amendment(root, slug, "canon:PRODUCT.md#%s" % section)
        _approve_to_approved(root, slug)
    for slug in ("one", "two"):
        write_drafted_canon(root, slug, "PRODUCT.md", "# Drafted by %s\n" % slug)
    finish.finish(root, "one")
    _refused_as_changed(root, "PRODUCT.md", slug="two")
    assert (paths(root).canon / "PRODUCT.md").read_text(encoding="utf-8") == "# Drafted by one\n"


def test_recording_the_new_starting_point_lets_finish_go_on(feature_pkg):
    root = feature_pkg
    doc = _document(root, "PRODUCT.md")
    _declared_draft(root)
    _approve_to_approved(root)
    doc.write_text("# Changed by the user\n", encoding="utf-8")
    _refused_as_changed(root, "PRODUCT.md")
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Changed by the user\nAnd by the package\n")
    assert run_mw(root, "canon", "baseline", SLUG, "PRODUCT.md") == (0, "PRODUCT.md: starting point recorded\n")
    code, out = run_mw(root, "package", "finish", SLUG)
    assert code == 0, out
    assert doc.read_text(encoding="utf-8") == "# Changed by the user\nAnd by the package\n"


@pytest.mark.parametrize("exists", [True, False])
def test_a_draft_with_no_starting_point_is_refused_when_its_document_exists(feature_pkg, exists):
    root = feature_pkg
    if exists:
        _document(root, "ARCHITECTURE.md")
    write_drafted_canon(root, SLUG, "ARCHITECTURE.md", "# Never declared\n")
    _approve_to_approved(root)
    if exists:
        _refused_as_changed(root, "ARCHITECTURE.md")
    else:
        finish.finish(root, SLUG)
        assert (paths(root).canon / "ARCHITECTURE.md").read_text(encoding="utf-8") == "# Never declared\n"


def test_the_drafted_index_is_protected_too(feature_pkg):
    root = feature_pkg
    canonedit.set_state(root, SLUG, "DESIGN.md", "present")
    assert package.load(root, SLUG).baselines == {"index.md": package.document_sha256(root, "index.md")}
    _approve_to_approved(root)
    index = paths(root).index
    index.write_text(index.read_text(encoding="utf-8") + "\nA note of the user's.\n", encoding="utf-8")
    _refused_as_changed(root, "index.md")


def test_a_redrafted_index_starts_from_the_current_one(feature_pkg):
    root = feature_pkg
    canonedit.set_state(root, SLUG, "DESIGN.md", "present")
    index = paths(root).index
    index.write_text(index.read_text(encoding="utf-8") + "\nA note of the user's.\n", encoding="utf-8")
    (package.dir_for(root, SLUG) / "canon" / "index.md").unlink()
    canonedit.set_state(root, SLUG, "DESIGN.md", "present")
    _approve_to_approved(root)
    finish.finish(root, SLUG)
    assert "A note of the user's." in index.read_text(encoding="utf-8")


def test_finish_refuses_a_draft_added_after_approval_that_is_not_a_project_document(feature_pkg):
    """A file under canon/ whose name is not a project document's cannot be a draft. Added after approval, it is
    turned away at finishing, counted and never named, even when the project has a file of the same name."""
    root = feature_pkg
    name = "zzmarkerzz.md"
    mine = _document(root, name, "mine\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "a file of the user's")
    _approve_to_approved(root)
    write_drafted_canon(root, SLUG, name, "theirs\n")
    code, out = run_mw(root, "package", "finish", SLUG)
    assert (code, out) == (2, (
        "refused: 1 problem in the drafts of package export-csv, so nothing was recorded.\n"
        "draft problem: a file in .masterwork/packages/export-csv/canon/ is not a project document, so it cannot be a "
        "draft\n"
        "A project document draft is named for the document, such as PRODUCT.md. Move any other file into its Role's "
        "own folder.\n"
        "Ask the Role that owns each document to redo its draft without these problems, then run mw package finish "
        "export-csv again.\n"))
    assert "zzmarkerzz" not in out
    assert mine.read_text(encoding="utf-8") == "mine\n"
    assert_still_open(root)
    write_drafted_canon(root, SLUG, "other-zzmarkerzz.md", "theirs\n")
    with pytest.raises(GuardError) as exc:  # the drafts' own check counts them too, wherever it runs
        drafts.take(root, SLUG, "mw package finish export-csv")
    assert "draft problem: 2 files in .masterwork/packages/export-csv/canon/ are not project documents, so they " \
           "cannot be drafts\n" in str(exc.value) and "zzmarkerzz" not in str(exc.value)


# --- finishing never follows a symbolic link ---

OUTSIDE = "outside the project\n"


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


def _refused_as_symlink(root, name, outside):
    held = {f.name: f.read_bytes() for f in outside.iterdir()}
    with pytest.raises(GuardError, match="%s is a symbolic link.*replace it with a real file or folder, then ask "
                                         "to finish again" % name):
        finish.finish(root, SLUG)
    assert {f.name: f.read_bytes() for f in outside.iterdir()} == held
    assert_still_open(root)


@pytest.mark.parametrize("link,target", [
    ("canon/PRODUCT.md", "PRODUCT.md"),
    ("adrs/01-x.md", "01-x.md"),
    ("canon", "."),
    ("adrs", "."),
])
def test_finish_refuses_a_symlinked_draft(approved_feature, outside, link, target):
    root = approved_feature
    _link(package.dir_for(root, SLUG) / link, outside / target)
    _refused_as_symlink(root, r"\.masterwork/packages/%s/%s" % (SLUG, link), outside)


def test_finish_refuses_a_symlinked_canon_destination(approved_feature, outside):
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    _link(paths(root).canon / "PRODUCT.md", outside / "PRODUCT.md")
    _refused_as_symlink(root, "masterwork/canon/PRODUCT.md", outside)


def test_finish_refuses_a_dangling_symlinked_destination(approved_feature, outside):
    root = approved_feature
    write_drafted_canon(root, SLUG, "EXPERIENCE.md", "# Experience\n")
    _link(paths(root).canon / "EXPERIENCE.md", outside / "new.md")
    _refused_as_symlink(root, "masterwork/canon/EXPERIENCE.md", outside)


def test_finish_refuses_a_symlinked_decisions_folder(approved_feature, outside):
    root = approved_feature
    write_adr(root, SLUG)
    paths(root).decisions.rmdir()
    _link(paths(root).decisions, outside)
    _refused_as_symlink(root, "masterwork/canon/decisions", outside)


def test_finish_refuses_to_supersede_a_symlinked_decision(approved_feature, outside):
    root = approved_feature
    _link(paths(root).decisions / "0001-old.md", outside / "01-x.md")
    write_adr(root, SLUG, title="Use TSV", supersedes=["0001"])
    _refused_as_symlink(root, "masterwork/canon/decisions/0001-old.md", outside)


@pytest.mark.parametrize("link", ["config.yaml", "canon/index.md", "canon/decisions"])
def test_first_finish_writes_no_setup_through_a_symlink(fresh_feature, outside, link):
    root = fresh_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\n")
    _link(paths(root).mw / link, outside / "new")
    _refused_as_symlink(root, "masterwork/%s" % link, outside)
    assert not (outside / "new").exists()


def test_finish_refuses_a_workfile_folder_that_is_a_symlink(tmp_path, outside):
    """A .masterwork that became a link after the package was created is still refused at finish."""
    _create(tmp_path)
    _approve_to_approved(tmp_path)
    shutil.move(str(tmp_path / ".masterwork"), str(outside / "store"))  # the folder became a link after creation
    (tmp_path / ".masterwork").symlink_to(outside / "store", target_is_directory=True)
    with pytest.raises(GuardError, match=r"^\.masterwork is a symbolic link.*Replace the link with a real folder, "
                                         r"then run the same command again\.$"):
        finish.finish(tmp_path, SLUG)  # the package's record is not even read through the link
    assert package._parse((outside / "store" / "packages" / SLUG / "package.md").read_text(encoding="utf-8"),
                          SLUG).state == "approved"
    assert not (tmp_path / "masterwork").exists()


def test_a_draft_changed_after_approval_is_what_finish_writes(approved_feature):
    """The README's known limit: approval fixes spec.md only, so the Facilitator shows drafts before finishing."""
    root = approved_feature
    write_drafted_canon(root, SLUG, "PRODUCT.md", "# Product\nWritten after approval.\n")
    finish.finish(root, SLUG)
    assert "Written after approval." in (paths(root).canon / "PRODUCT.md").read_text(encoding="utf-8")


# --- abandoning ---

def test_abandon_archives_without_touching_git(initialized):
    root = initialized
    b = briefs.create(root, "Export to CSV")
    _create(root, SLUG, "feature", "--brief", b.id)
    state.advance(root, SLUG, "shaping")
    before = git_state(root)
    assert finish.abandon(root, SLUG) is None
    assert archived(root).state == "abandoned" and not package.dir_for(root, SLUG).exists()
    assert git_state(root) == before
    assert (briefs.get(root, b.id).status, briefs.get(root, b.id).package) == ("proposed", None)


def _held_key(root, folder):
    """The production record's key for line hashes in a package.md, or None, and whether the word is there at all."""
    text = (folder / "package.md").read_text(encoding="utf-8")
    meta, _ = frontmatter.split(text, "package.md")
    return (meta.get("production") or {}).get("salt"), "salt" in text


def test_the_key_is_gone_after_finish_abandon_and_a_finish_by_hand(tmp_path, reuse_state, monkeypatch):
    import test_production as tp
    # finished after a run to its final approval
    root = reuse_state("finish-at-gate", tp.build_at_gate)
    key = _held_key(root, package.dir_for(root, SLUG))[0]
    assert key is not None and len(key) == 64
    tp.ok(root, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Asked; yes.")
    finish.finish(root, SLUG)
    assert _held_key(root, paths(root).archive / SLUG) == (None, False)
    assert not [f for f in root.rglob("*") if f.is_file() and ".git/" not in f.as_posix()
                and key.encode("ascii") in f.read_bytes()]
    # abandoned in production
    other = tmp_path / "abandoned"
    other.mkdir()
    tp.build_started(other)
    assert _held_key(other, package.dir_for(other, SLUG))[0] is not None
    finish.abandon(other, SLUG)
    assert _held_key(other, paths(other).archive / SLUG) == (None, False)
    # finished by hand after an amend and the plan set aside: an amend keeps the key (B-0021)
    by_hand = tmp_path / "by-hand"
    by_hand.mkdir()
    tp.build_started(by_hand)
    kept = package.load(by_hand, SLUG).production["salt"]
    state.amend(by_hand, SLUG, "change what was agreed")
    assert package.load(by_hand, SLUG).production["salt"] == kept
    tp.ok(by_hand, "production", "set-aside", SLUG)
    tp.approve(by_hand)
    manifest = (package.dir_for(by_hand, SLUG) / "package.md").read_bytes()
    # a failed archive puts everything back, the key included
    archived_manifest, real, calls = paths(by_hand).archive / SLUG / "package.md", project.write_own, []

    def write_own(root_, path, data):
        calls.append(path)
        if path == archived_manifest and len(calls) == 1:  # the archived copy's change; putting it back works
            raise project.Unwritable("failed", path)
        return real(root_, path, data)
    monkeypatch.setattr(project, "write_own", write_own)
    with pytest.raises(GuardError):
        finish.finish(by_hand, SLUG)
    assert (package.dir_for(by_hand, SLUG) / "package.md").read_bytes() == manifest
    assert _held_key(by_hand, package.dir_for(by_hand, SLUG))[0] == kept
    monkeypatch.setattr(project, "write_own", real)
    finish.finish(by_hand, SLUG)
    assert _held_key(by_hand, paths(by_hand).archive / SLUG) == (None, False)
    assert archived(by_hand).state == "finished"


def test_cli_abandon(feature_pkg):
    assert run_mw(feature_pkg, "package", "abandon", SLUG) == (0, "abandoned package export-csv\n")
    code, out = run_mw(feature_pkg, "package", "abandon", "nope")
    assert (code, out) == (2, "refused: no open package named nope. There are no open packages. /masterwork:new-feature starts one.\n")


def test_finish_and_abandon_clear_the_current_package(initialized):
    root = initialized
    pointer = paths(root).current
    for slug in ("one", "two", "three"):
        _create(root, slug)
    _approve_to_approved(root, "one")
    finish.finish(root, "one")  # not the current package: the pointer stays
    assert package.current(root) == "three"
    finish.abandon(root, "two")
    assert package.current(root) == "three"
    finish.abandon(root, "three")
    assert package.current(root) is None and not pointer.exists()
    _create(root, "four")
    _approve_to_approved(root, "four")
    finish.finish(root, "four")
    assert not pointer.exists()


def test_a_pointer_that_cannot_be_cleared_does_not_fail_a_finished_package(approved_feature, monkeypatch):
    root = approved_feature
    real = Path.unlink

    def unlink(self, *args, **kwargs):
        if self == paths(root).current:
            raise OSError("read-only")
        return real(self, *args, **kwargs)
    monkeypatch.setattr(Path, "unlink", unlink)
    code, out = run_mw(root, "package", "finish")
    assert code == 0 and "finished package %s." % SLUG in out, out
    assert package.current(root) is None  # it names an archived package
