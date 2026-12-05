from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git_state, run_mw
from masterwork import GuardError, briefs, finish, package
from masterwork import escalation

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


def test_create_and_list(initialized):
    b = briefs.create(initialized, "Export to CSV")
    assert (b.id, b.status, b.title) == ("B-0001", "proposed", "Export to CSV")
    assert b.path.name == "B-0001-export-to-csv.md"
    text = b.path.read_text(encoding="utf-8")
    for section in ("## Problem", "## Who it's for", "## Why now", "## Rough shape",
                    "## Canonical sections likely touched", "## Open questions"):
        assert section in text
    assert briefs.list_all(initialized) == [b]


def test_brief_create_makes_the_local_folder_ignore_itself(git_repo):
    ignore = git_repo / ".masterwork" / ".gitignore"
    briefs.create(git_repo, "Export to CSV")
    assert ignore.read_text() == "*\n"
    ignore.unlink()
    briefs.record_exploration(git_repo, [("A", "dropped: x")])
    assert ignore.read_text() == "*\n"


def test_ids_increment_and_list_is_sorted(initialized):
    briefs.create(initialized, "First")
    second = briefs.create(initialized, "Second")
    assert second.id == "B-0002"
    assert [b.id for b in briefs.list_all(initialized)] == ["B-0001", "B-0002"]


def test_title_needs_letters_or_digits(initialized):
    with pytest.raises(GuardError, match="title"):
        briefs.create(initialized, "!!!")


def test_briefs_are_never_committed(initialized):
    before = git_state(initialized)
    briefs.create(initialized, "Export to CSV")
    assert git_state(initialized) == before


def test_taking_brief_links_package(initialized):
    b = briefs.create(initialized, "Export to CSV")
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", b.id)
    assert code == 0, out
    got = briefs.list_all(initialized)[0]
    assert (got.status, got.package) == ("taken", "export-csv")
    assert package.load(initialized, "export-csv").brief == b.id


def test_unknown_brief_refuses_before_anything_is_written(initialized):
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", "B-0099")
    assert code == 2 and out.startswith("refused: ")
    assert not package.dir_for(initialized, "export-csv").exists()


def test_unknown_id_in_set_status_is_a_guard_error(initialized):
    with pytest.raises(GuardError):
        briefs.set_status(initialized, "B-0042", "declined", reason="no")


def test_status_validation(initialized):
    b = briefs.create(initialized, "x")
    with pytest.raises(GuardError):
        briefs.set_status(initialized, b.id, "archived")
    with pytest.raises(GuardError, match="package"):
        briefs.set_status(initialized, b.id, "taken")
    with pytest.raises(GuardError, match="reason"):
        briefs.set_status(initialized, b.id, "declined")
    with pytest.raises(GuardError, match="reason"):
        briefs.set_status(initialized, b.id, "declined", reason="   ")


def test_declined_keeps_reason(initialized):
    b = briefs.create(initialized, "x")
    got = briefs.set_status(initialized, b.id, "declined", reason="no users asked")
    assert (got.status, got.reason, got.package) == ("declined", "no users asked", None)
    assert briefs.list_all(initialized)[0].reason == "no users asked"


def test_abandon_returns_brief_to_proposed(initialized):
    b = briefs.create(initialized, "Export to CSV")
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", b.id)
    assert code == 0, out
    finish.abandon(initialized, "export-csv")
    got = briefs.list_all(initialized)[0]
    assert (got.status, got.package) == ("proposed", None)


def test_exploration_record_writes_each_idea(initialized):
    before = git_state(initialized)
    p = briefs.record_exploration(initialized, [("CSV export", "briefed as B-0001"),
                                                ("Plugin API", "dropped: no users asked")])
    text = p.read_text(encoding="utf-8")
    assert "Plugin API" in text and "dropped" in text and "CSV export" in text
    assert p.parent == initialized / ".masterwork" / "briefs" / "explorations"
    assert git_state(initialized) == before


def test_exploration_never_overwrites(initialized):
    first = briefs.record_exploration(initialized, [("A", "dropped: x")])
    second = briefs.record_exploration(initialized, [("B", "dropped: y")])
    assert first != second
    assert first.name.endswith("-1.md") and second.name.endswith("-2.md")
    assert "A" in first.read_text(encoding="utf-8") and "B" in second.read_text(encoding="utf-8")


def test_cli_brief_and_exploration(initialized):
    before = git_state(initialized)
    code, out = run_mw(initialized, "brief", "create", "--title", "Export to CSV")
    assert code == 0 and "B-0001" in out
    code, out = run_mw(initialized, "brief", "status", "B-0001", "declined", "--reason", "no users asked")
    assert code == 0, out
    code, out = run_mw(initialized, "brief", "list")
    assert code == 0 and "B-0001" in out and "declined" in out
    code, out = run_mw(initialized, "exploration", "record", "--idea", "CSV export::briefed as B-0001",
                       "--idea", "Plugin API::dropped: no users asked")
    assert code == 0, out
    assert git_state(initialized) == before


def test_cli_malformed_idea_refused(initialized):
    code, out = run_mw(initialized, "exploration", "record", "--idea", "no separator here")
    assert code == 2 and out.startswith("refused: ")
    code, out = run_mw(initialized, "exploration", "record", "--idea", "::no title")
    assert code == 2 and out.startswith("refused: ")
    code, out = run_mw(initialized, "exploration", "record", "--idea", "title::")
    assert code == 2 and out.startswith("refused: ")


def test_taken_brief_refused_with_no_package_created(initialized):
    b = briefs.create(initialized, "Export to CSV")
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", b.id)
    assert code == 0, out
    code, out = run_mw(initialized, "package", "create", "export-two", "--kind", "feature",
                       "--title", "Export again", "--brief", b.id)
    assert code == 2 and out.startswith("refused: ")
    assert "taken" in out and "export-csv" in out
    assert not package.dir_for(initialized, "export-two").exists()


def test_a_hand_edited_brief_status_cannot_add_a_line_to_the_refusal(initialized):
    b = briefs.create(initialized, "Export to CSV")
    text = b.path.read_text(encoding="utf-8")
    edited = text.replace("status: proposed", 'status: "taken\\nrefused: zzmarkerzz"', 1)
    edited = edited.replace("package: null", 'package: "demo\\nrefused: zzmarkerzz"', 1)
    assert edited != text
    b.path.write_text(edited, encoding="utf-8")
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", b.id)
    assert code == 2 and out.startswith("refused: ")
    assert len(out.rstrip("\n").splitlines()) == 1, out
    assert "\nrefused:" not in out


def test_declined_brief_refused(initialized):
    b = briefs.create(initialized, "Plugin API")
    briefs.set_status(initialized, b.id, "declined", reason="no users asked")
    code, out = run_mw(initialized, "package", "create", "plugin-api", "--kind", "feature",
                       "--title", "Plugin API", "--brief", b.id)
    assert code == 2 and out.startswith("refused: ") and "declined" in out
    assert not package.dir_for(initialized, "plugin-api").exists()


def test_abandon_with_missing_brief_completes_and_warns(initialized):
    b = briefs.create(initialized, "Export to CSV")
    code, out = run_mw(initialized, "package", "create", "export-csv", "--kind", "feature",
                       "--title", "Export", "--brief", b.id)
    assert code == 0, out
    b.path.unlink()
    code, out = run_mw(initialized, "package", "abandon", "export-csv")
    assert code == 0, out
    assert "warning: brief B-0001 not found; its status was not updated" in out
    assert not package.dir_for(initialized, "export-csv").exists()
