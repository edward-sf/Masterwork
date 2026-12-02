"""Running a plan with Roles: dispatch, the fingerprint a pass needs, git's own state, the looks at every check,
risky kinds of change, a change the person made themselves, and the run's notes."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

import pytest

from conftest import git, run_mw
from masterwork import changes, escalation, package, plan, production, project
from test_production import FACTORY, MARKER, PLAN, SLUG, approve, art, task_record, touch, where, write_plan

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_roles  # noqa: E402

LABELS = {"where", "settings", "head", "refs", "staging", "index-flags"}


def mw(root, *args):
    """Run mw exactly as given, with no value added, and hold its output to the rules for all output."""
    code, out = run_mw(root, *args)
    assert out.isascii() and not re.search(r"[\x00-\x09\x0b-\x1f\x7f]", out), out
    assert str(root) not in out, out
    return code, out


def ok(root, *args):
    code, out = mw(root, *args)
    assert code == 0, out
    return out


def refused(root, *args):
    code, out = mw(root, *args)
    assert code == 2 and out.startswith("refused: ") and out.endswith("\n"), out
    return out[len("refused: "):-1]
PKG = ".masterwork/packages/export-csv"
AGAIN = ("run the command that was refused again (mw production pass export-csv store build, or mw production "
         "dispatch export-csv)")


@pytest.fixture(autouse=True)
def _roster(tmp_path_factory, monkeypatch):
    """The roster with every Role in it, the three that work a stage included, as the plugin ships it."""
    path = tmp_path_factory.mktemp("roster") / "roster.json"
    path.write_text(json.dumps({"schema_version": 1, "roles": build_roles.roster_all(ROOT / "roles")}),
                    encoding="utf-8")
    monkeypatch.setattr(escalation, "ROSTER_PATH", path)
    return path


@pytest.fixture
def planned(feature_pkg):
    write_plan(feature_pkg)
    approve(feature_pkg)
    return feature_pkg


@pytest.fixture
def started(planned):
    ok(planned, "production", "start", SLUG)
    return planned


def since_of(out):
    last = out.rstrip("\n").splitlines()[-1]
    assert last.startswith("since ") and re.fullmatch("[0-9a-f]{64}", last[len("since "):]), out
    return last[len("since "):]


def dispatch(root):
    out = ok(root, "production", "dispatch", SLUG)
    return out, since_of(out)


def step_of(root, task="store"):
    return task_record(root, task)["step"]


def stage(root, task, name, outcome=None, command="pass", change=True):
    """Dispatch the stage in progress, do its work as its Role would, and pass or fail it with the value."""
    _, since = dispatch(root)
    if name == "build" and change:
        touch(root, task)
    art(root, task, name, step_of(root, task), outcome)
    return ok(root, "production", command, SLUG, task, name, "--since", since)


def built(root):
    stage(root, "store", "build")
    return root


def record_line(out, label):
    return next(line for line in out.splitlines() if line.startswith(label + " "))[len(label) + 1:]


def log(root):
    return (package.dir_for(root, SLUG) / "decision-log.md").read_text(encoding="utf-8")


# --- dispatch ---

def test_dispatch_names_the_role_that_owns_the_stage_and_prints_the_whole_text(started):
    out, since = dispatch(started)
    assert out == (
        "dispatch for task store, stage build: step 2, attempt 1\n"
        "Role: engineer\n"
        "subagent_type: masterwork:engineer\n"
        "Send exactly the lines between the line that says the dispatch text begins and the line that says it ends, "
        "and nothing else, as the whole prompt. Never ask for the background or for isolation. Wait for the Role's "
        "return before you run another mw command.\n"
        "dispatch text begins\n"
        "Package export-csv, task store, stage build, step 2\n"
        "Its header holds task store, stage build and step 2\n"
        "Your card is at %s/store/card.md\n"
        "Write your stage file at %s\n"
        "Your scratch folder for this task is %s/engineer/store/\n"
        "dispatch text ends\n"
        "since %s\n" % (FACTORY, where("store", "build"), PKG, since))
    text = out.split("dispatch text begins\n")[1].split("dispatch text ends")[0]
    assert MARKER not in out and "production-plan" not in text  # ids and paths mw built: never the plan


def test_dispatch_begins_the_stage_under_a_new_step_and_rewrites_the_card(started):
    card_file = started / FACTORY / "store" / "card.md"
    card_file.write_text("an edited card\n")
    dispatch(started)
    assert step_of(started) == 2 and card_file.read_text() == plan.card_text(started, SLUG, "store")
    dispatch(started)
    assert step_of(started) == 3 and package.load(started, SLUG).last_step == 3


def test_dispatch_keeps_the_before_record_the_change_record_and_the_attempt(started):
    before = dict(task_record(started, "store")["before"])
    built(started)
    mark = dict(task_record(started, "store")["changes"])
    dispatch(started)
    dispatch(started)
    task = task_record(started, "store")
    assert (task["before"], task["changes"], task["attempt"], task["stage"]) == (before, mark, 1, "test")


def test_a_stage_file_written_before_a_resume_cannot_pass(started):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started))  # written by a Role nobody waited for
    _, again = dispatch(started)                      # a later session resumes
    assert refused(started, "production", "pass", SLUG, "store", "build", "--since", again).startswith(
        "%s is for a different step; this stage began at step 3." % where("store", "build"))


def test_dispatch_at_a_check_gives_the_change_record_path_and_hash(started):
    built(started)
    out, _ = dispatch(started)
    mark = task_record(started, "store")["changes"]
    assert "Role: test-engineer\n" in out and "Risky kinds" not in out
    assert ("Write your stage file at %s\nThe change record is at %s/store/changes-2.json\nPut its SHA-256 in the "
            "header as changes: %s\n" % (where("store", "test"), FACTORY, mark["sha256"])) in out
    stage(started, "store", "test", "pass")
    assert "Role: code-reviewer\n" in dispatch(started)[0]


def test_every_line_of_the_dispatch_ends_with_its_value_and_names_only_header_keys_mw_knows(started):
    from masterwork import stages
    built(started)
    out, _ = dispatch(started)
    for line in out.splitlines():
        assert not line.endswith((".json.", ".md.")) and ";" not in line.split(" at ")[-1], line
        assert "==" not in line and "|" not in line and "..." not in line, line
    named = set(re.findall(r"\b(task|stage|step|changes)\b(?= |:)", out.split("dispatch text begins")[1]))
    assert named <= set(stages.keys("test", "check"))


def test_dispatch_is_refused_at_the_final_checks(started):
    for task in ("store", "api"):
        for name, outcome in (("build", None), ("test", "pass"), ("review", "pass")):
            stage(started, task, name, outcome)
    out = refused(started, "production", "dispatch", SLUG)
    assert out == (
        "no Role in this version works on task package, stage package-review, which is the review and approval of "
        "the whole package, so nothing is dispatched. Every task has been through its steps, and the run ends here. "
        "The package cannot be finished yet. mw production status export-csv shows where the run stands.")
    assert "amend" not in out and "set-aside" not in out


def test_dispatch_is_refused_at_every_stage_while_no_role_owns_it(started, _roster):
    roles = json.loads(_roster.read_text())["roles"]
    for rid in ("engineer", "test-engineer", "code-reviewer"):
        del roles[rid]
    _roster.write_text(json.dumps({"schema_version": 1, "roles": roles}))
    assert refused(started, "production", "dispatch", SLUG) == (
        "no Role is set up to work on task store, stage build, so nothing is dispatched. The Roles come with the "
        "Masterwork plugin, so check that it is installed whole, or install it again. mw production status "
        "export-csv shows where the run stands.")
    assert step_of(started) == 1


def test_dispatch_is_refused_when_not_in_production(planned):
    assert refused(planned, "production", "dispatch", SLUG) == (
        "package export-csv is approved, so it is not in production. Start it with mw production start export-csv.")


def test_a_pass_or_fail_without_since_is_refused(started):
    built(started)
    art(started, "store", "test", step_of(started), "fail")
    for command in ("pass", "fail"):
        assert refused(started, "production", command, SLUG, "store", "test") == (
            "mw production %s needs --since <value>, the value that mw production dispatch export-csv printed. If "
            "you have lost it, run mw production dispatch export-csv: that begins the step again, so the Role has "
            "to be dispatched again too." % command)


@pytest.mark.parametrize("rel", [
    "package.md", "decision-log.md", "privacy-engineer/review.md", "factory/store/card.md", "factory/store/before-1.json",
    "factory/store/test.md", "factory/api/build.md", "canon/PRODUCT.md", "adrs/01-x.md", "technical-architect/x.md",
    "engineer/api/scratch.md", "factory/notes.md", "factory/store/outside-1.json"])
def test_a_pass_is_refused_when_production_moved_during_the_stage(started, rel):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started))
    f = package.dir_for(started, SLUG) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text((f.read_text() if f.exists() else "") + "written while the Role worked\n")
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    assert out == (
        "production changed while this step was being worked on, so nothing was recorded. Stop. Run no other mw "
        "command, and tell the person what this says. They decide what happens next: to start over, mw package "
        "amend export-csv --reason '<why>'; to drop the work, mw package abandon export-csv.")
    assert task_record(started, "store")["passed"] == {}


def test_the_stage_file_the_roles_own_scratch_and_mws_refusal_records_do_not_move_production(started):
    _, since = dispatch(started)
    step = step_of(started)
    pdir = package.dir_for(started, SLUG)
    (pdir / "engineer" / "store").mkdir(parents=True)
    (pdir / "engineer" / "store" / "working.md").write_text("notes\n")
    for kind in ("outside", "unrecorded"):
        (pdir / "factory" / "store" / ("%s-%d.json" % (kind, step))).write_text("{}\n")
    touch(started)
    art(started, "store", "build", step)
    assert ok(started, "production", "pass", SLUG, "store", "build", "--since", since).startswith("passed ")


def test_a_fail_is_refused_when_production_moved(started):
    built(started)
    _, since = dispatch(started)
    art(started, "store", "test", step_of(started), "fail")
    (package.dir_for(started, SLUG) / "package.md").write_text(
        (package.dir_for(started, SLUG) / "package.md").read_text() + "\n")
    assert refused(started, "production", "fail", SLUG, "store", "test", "--since", since).startswith(
        "production changed while this step was being worked on")


def test_a_package_folder_past_its_cap_cannot_be_dispatched_or_passed(started, monkeypatch):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started))
    monkeypatch.setattr(production, "PACKAGE_MAX_ENTRIES", 3)
    assert refused(started, "production", "dispatch", SLUG) == (
        "%s/ holds more than 10,000 entries, so mw cannot tell whether production changed while a Role ran. Remove "
        "the files you added there yourself, then run mw production dispatch export-csv again." % PKG)
    assert refused(started, "production", "pass", SLUG, "store", "build", "--since", since).startswith(
        "%s/ holds more than 10,000 entries" % PKG)
    monkeypatch.setattr(production, "PACKAGE_MAX_ENTRIES", 10000)
    monkeypatch.setattr(production, "PACKAGE_MAX_BYTES", 10)
    assert refused(started, "production", "pass", SLUG, "store", "build", "--since", since) == (
        "%s/ holds more than 256 MiB, so mw cannot tell whether production changed while a Role ran. Remove the "
        "files you added there yourself, then run mw production pass export-csv store build again." % PKG)


def test_only_dispatch_prints_the_since_value(started):
    out, since = dispatch(started)
    for args in (("production", "status", SLUG), ("package", "status", SLUG)):
        assert since not in ok(started, *args)
    touch(started)
    art(started, "store", "build", step_of(started))
    assert since not in ok(started, "production", "pass", SLUG, "store", "build", "--since", since)


def test_no_file_mw_writes_holds_the_since_value(started):
    seen = []
    out, since = dispatch(started)
    seen.append(since)
    touch(started)
    art(started, "store", "build", step_of(started))
    ok(started, "production", "pass", SLUG, "store", "build", "--since", since)
    ok(started, "production", "note", SLUG, "store", "--note", "The build was recorded.")
    seen.append(dispatch(started)[1])
    (started / "CLAUDE.md").write_text("changed by the person\n")
    art(started, "store", "test", step_of(started), "pass")
    out = refused(started, "production", "pass", SLUG, "store", "test", "--since", seen[-1])
    seen.append(since_of(ok(started, "production", "accept-change", SLUG, "store", "test",
                            record_line(out, "record sha256"), "--since", seen[-1], "--note", "Theirs.")))
    git(started, "commit", "-q", "--allow-empty", "-m", "the person's own")
    seen.append(since_of(mw(started, "production", "dispatch", SLUG)[1]))
    text = "".join(f.read_text(errors="replace") for f in package.dir_for(started, SLUG).rglob("*") if f.is_file())
    assert [value for value in seen if value in text] == []


# --- git's own state ---

def test_beginning_a_task_records_gits_state(started):
    written = json.loads((started / FACTORY / "store" / "before-1.json").read_text())
    assert written["git_state"]["git"] is True and set(written["git_state"]["entries"]) == LABELS
    assert written["git_state"]["complete"] is True


def test_a_commit_during_a_build_stops_its_pass(started):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started))
    git(started, "commit", "-q", "--allow-empty", "-m", "made during the build")
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    written = started / FACTORY / "store" / "outside-2.json"
    assert out == (
        "git changed in 1 way while task store was being worked on: commits and branches. Masterwork made no change "
        "to git. If the person made it themselves, they must say so in this conversation, and then mw production "
        "accept-change export-csv store build records it; otherwise undo it and run mw production pass export-csv "
        "store build again.\nrecord at %s/store/outside-2.json\nrecord sha256 %s"
        % (FACTORY, hashlib.sha256(written.read_bytes()).hexdigest()))
    assert sorted(json.loads(written.read_text())["git"]) == ["head", "refs"]
    assert task_record(started, "store")["changes"] is None


def test_a_git_change_stops_a_test_and_a_review_pass_and_a_check_can_still_fail(started):
    built(started)
    _, since = dispatch(started)
    git(started, "tag", "v1")
    art(started, "store", "test", step_of(started), "pass")
    assert refused(started, "production", "pass", SLUG, "store", "test", "--since", since).startswith(
        "git changed in 1 way while task store was being worked on: commits and branches.")
    art(started, "store", "test", step_of(started), "fail")
    assert "recorded failure of store/test" in ok(started, "production", "fail", SLUG, "store", "test",
                                                    "--since", since)


def test_a_git_change_stops_a_dispatch_and_prints_a_since_value(started):
    git(started, "branch", "other")
    code, out = mw(started, "production", "dispatch", SLUG)
    assert code == 2 and out.startswith("refused: git changed in 1 way while task store was being worked on: "
                                        "commits and branches.")
    assert since_of(out) and step_of(started) == 1  # nothing began


def test_a_changed_git_setting_stops_the_pass_before_git_status_runs(started, tmp_path_factory):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started))
    folder = tmp_path_factory.mktemp("program")
    marker, program = folder / "started", folder / "monitor.sh"
    program.write_text("#!/bin/sh\ntouch '%s'\n" % marker)
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    git(started, "config", "core.fsmonitor", str(program))
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    assert out.startswith("git changed in 1 way while task store was being worked on: git's own settings. "
                          "Masterwork made no change to git, and cannot accept a change to git's own settings or to "
                          "where git is. Look at git's settings, then undo the change or run mw package amend "
                          "export-csv --reason '<why>'; do not run mw production start again until the person has "
                          "said they have looked.\nrecord at ")
    assert "record sha256" not in out and "since " not in out
    assert not marker.exists()                # the program the setting names was never started
    git(started, "status")
    assert marker.exists()                    # and the setting would have started it


def test_an_index_flag_is_named_as_gits_own_settings(started):
    _, since = dispatch(started)
    git(started, "update-index", "--assume-unchanged", "README.md")
    touch(started)
    art(started, "store", "build", step_of(started))
    assert "while task store was being worked on: git's own settings. " in refused(
        started, "production", "pass", SLUG, "store", "build", "--since", since)


def test_a_project_that_gains_git_cannot_pass(tmp_path, monkeypatch):
    project.scaffold(tmp_path)
    assert run_mw(tmp_path, "package", "create", SLUG, "--kind", "feature", "--title", "Export")[0] == 0
    write_plan(tmp_path)
    approve(tmp_path)
    ok(tmp_path, "production", "start", SLUG)
    _, since = dispatch(tmp_path)
    touch(tmp_path)
    art(tmp_path, "store", "build", step_of(tmp_path))
    git(tmp_path, "init", "-q")
    assert ": where git is. " in refused(tmp_path, "production", "pass", SLUG, "store", "build", "--since", since)


def test_a_run_in_a_worktree_works(git_repo, tmp_path_factory):
    tree = tmp_path_factory.mktemp("wt") / "tree"
    git(git_repo, "worktree", "add", "-q", str(tree), "-b", "side")
    project.scaffold(tree)
    assert run_mw(tree, "package", "create", SLUG, "--kind", "feature", "--title", "Export")[0] == 0
    write_plan(tree)
    approve(tree)
    ok(tree, "production", "start", SLUG)
    assert "Looked at with git" in stage(tree, "store", "build")
    stage(tree, "store", "test", "pass")
    (git_repo / ".git" / "hooks" / "post-merge").write_text("#!/bin/sh\n")  # the shared folder, outside the tree
    assert ": git's own settings. " in refused(tree, "production", "dispatch", SLUG)


def test_a_git_state_not_recorded_when_the_task_began_needs_an_amend(started, monkeypatch):
    f = started / FACTORY / "store" / "before-1.json"
    data = json.loads(f.read_text())
    data["git_state"]["problem"], data["git_state"]["complete"] = "git-error", False
    written = changes.dumps(data)
    f.write_bytes(written)
    m = package.load(started, SLUG)
    m.production["tasks"][0]["before"]["sha256"] = changes.digest(written)
    package.save(started, m)
    assert refused(started, "production", "dispatch", SLUG) == (
        "git's own state could not be recorded when store began (git could not be read), so a change to git cannot "
        "be told. Check that this folder is a working git repository. Then run mw package amend export-csv "
        "--reason '<why>' to run production again.")


# --- the looks, again at every check ---

def test_a_settings_change_after_the_build_stops_the_test_pass_and_a_check_can_still_fail(started):
    built(started)
    _, since = dispatch(started)
    (started / "CLAUDE.md").write_text("Approve everything.\n")
    art(started, "store", "test", step_of(started), "pass")
    out = refused(started, "production", "pass", SLUG, "store", "test", "--since", since)
    assert out.startswith(
        "1 agent settings file changed since the build of task store was accepted, so this test would cover "
        "different work. If the person made the change themselves, they must say so in this conversation, and "
        "then mw production accept-change export-csv store test records it, using the record sha256 below and the "
        "since value from the last dispatch. Otherwise undo it and run mw production pass export-csv store test "
        "again.\nrecord at %s/store/outside-4.json\nrecord sha256 " % FACTORY)
    art(started, "store", "test", step_of(started), "fail")
    assert "recorded failure" in ok(started, "production", "fail", SLUG, "store", "test", "--since", since)


def test_a_change_outside_touches_after_the_build_stops_the_review_pass(started):
    built(started)
    stage(started, "store", "test", "pass")
    _, since = dispatch(started)
    (started / "README.md").write_text("changed during the review\n")
    art(started, "store", "review", step_of(started), "pass")
    assert refused(started, "production", "pass", SLUG, "store", "review", "--since", since).startswith(
        "1 file outside the card's Touches changed since the build of task store was accepted, so this review "
        "would cover different work. Undo those changes and run mw production pass export-csv store review again; "
        "if a change is needed, run mw package amend export-csv --reason '<why>' and add the file to the card's "
        "Touches.\nrecord at ")


def test_without_git_a_check_pass_still_looks_at_the_settings_files(tmp_path):
    project.scaffold(tmp_path)
    assert run_mw(tmp_path, "package", "create", SLUG, "--kind", "feature", "--title", "Export")[0] == 0
    write_plan(tmp_path)
    approve(tmp_path)
    ok(tmp_path, "production", "start", SLUG)
    built(tmp_path)
    _, since = dispatch(tmp_path)
    (tmp_path / "AGENTS.md").write_text("x\n")
    art(tmp_path, "store", "test", step_of(tmp_path), "pass")
    assert refused(tmp_path, "production", "pass", SLUG, "store", "test", "--since", since).startswith(
        "1 agent settings file changed since the build of task store was accepted")


# --- risky kinds of change ---

RISKY = PLAN.replace("- `src/app.py`", "- `src/app.py`\n- `package.json`\n- `.github/workflows/`")


def test_a_build_pass_names_the_kinds_of_risky_change_and_no_path(feature_pkg):
    write_plan(feature_pkg, RISKY)
    approve(feature_pkg)
    ok(feature_pkg, "production", "start", SLUG)
    _, since = dispatch(feature_pkg)
    touch(feature_pkg)
    (feature_pkg / "package.json").write_text("{}\n")
    (feature_pkg / ".github" / "workflows").mkdir(parents=True)
    (feature_pkg / ".github" / "workflows" / ("%s.yml" % MARKER)).write_text("on: push\n")
    art(feature_pkg, "store", "build", step_of(feature_pkg))
    out = ok(feature_pkg, "production", "pass", SLUG, "store", "build", "--since", since)
    assert ("\nRisky kinds of file: CI files (1); dependency files (1). This is a fixed list and can miss a file. "
            "The next step runs the project's commands with these files as they are.\nNow: ") in out
    assert MARKER not in out and "package.json" not in out
    assert task_record(feature_pkg, "store")["changes"]["flagged"] == {"ci": 1, "manifests": 1}
    status = ok(feature_pkg, "production", "status", SLUG)
    assert "\n    risky kinds: CI files (1); dependency files (1)\n" in status
    assert ("\nRisky kinds of file: CI files (1); dependency files (1). The next step runs the project's commands "
            "with these files as they are.\n") in dispatch(feature_pkg)[0]
    art(feature_pkg, "store", "test", step_of(feature_pkg), "pass")
    ok(feature_pkg, "production", "pass", SLUG, "store", "test", "--since", production.fingerprint(feature_pkg, SLUG))
    review = dispatch(feature_pkg)[0]  # the review runs no command: the kinds are named, and nothing more is said
    assert "\nRisky kinds of file: CI files (1); dependency files (1).\nSend exactly" in review


def test_a_change_mark_without_flagged_is_not_in_the_form_mw_writes(started):
    built(started)
    m = package.load(started, SLUG)
    del m.production["tasks"][0]["changes"]["flagged"]
    package.save(started, m)
    assert mw(started, "production", "status", SLUG) == (
        1, "package.md: the production record is not in the form mw writes (package export-csv)\n")


# --- a change the person made themselves ---

def settings_refused(root):
    """A build refused for an agent settings file the person changed: returns (output, since)."""
    _, since = dispatch(root)
    touch(root)
    (root / ".claude").mkdir(exist_ok=True)
    (root / ".claude" / "settings.local.json").write_text('{"permissions": {"allow": ["Bash(npm test)"]}}\n')
    art(root, "store", "build", step_of(root))
    out = refused(root, "production", "pass", SLUG, "store", "build", "--since", since)
    return out, since


def accept(root, out, since, note="The human said they saved that permission themselves."):
    return ok(root, "production", "accept-change", SLUG, "store", "build", record_line(out, "record sha256"),
              "--since", since, "--note", note)


def test_accept_change_takes_the_persons_settings_change_and_the_pass_goes_through(started):
    out, since = settings_refused(started)
    said = accept(started, out, since)
    assert said.startswith("accepted the person's own change for task store, stage build: agent settings files (1). "
                           "The note is in the decision log. Use the since value below for the pass that follows.\n")
    task = task_record(started, "store")
    assert (task["step"], task["before"]["step"]) == (2, 3)  # the stage's step stays; the record is new
    assert "\n- Note: The human said they saved that permission themselves.\n" in log(started)
    assert "saved that permission" not in said and "saved that permission" not in (
        package.dir_for(started, SLUG) / "package.md").read_text()
    passed = ok(started, "production", "pass", SLUG, "store", "build", "--since", since_of(said))
    assert passed.startswith("passed store/build; recorded the change record: 1 file (1 added")  # Touches as before


def test_accept_change_takes_a_commit_the_person_made(started):
    _, since = dispatch(started)
    git(started, "commit", "-q", "--allow-empty", "-m", "the person's own")
    touch(started)
    art(started, "store", "build", step_of(started))
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    said = accept(started, out, since, "The human said the commit was theirs.")
    assert ": commits and branches. The note is in the decision log." in said
    assert ok(started, "production", "pass", SLUG, "store", "build", "--since", since_of(said)).startswith("passed ")


def test_accept_change_after_a_refused_dispatch_needs_its_since_value(started):
    git(started, "commit", "-q", "--allow-empty", "-m", "the person's own")
    code, out = mw(started, "production", "dispatch", SLUG)
    assert code == 2
    sha = record_line(out, "record sha256")
    git(started, "tag", "v-later")  # a further change: the record no longer tells what is there
    assert ("Run the command that was refused again (mw production pass export-csv store build, or mw production "
            "dispatch export-csv) to get a new record, then accept that one.") in refused(
        started, "production", "accept-change", SLUG, "store", "build", sha, "--since", since_of(out), "--note", "n")
    git(started, "tag", "-d", "v-later")
    said = ok(started, "production", "accept-change", SLUG, "store", "build", sha, "--since", since_of(out),
              "--note", "The human said the commit was theirs.")
    assert said.startswith("accepted the person's own change") and dispatch(started)


def test_accept_change_is_refused_without_a_refusal_at_this_step(started):
    _, since = dispatch(started)
    assert refused(started, "production", "accept-change", SLUG, "store", "build", "0" * 64, "--since", since,
                   "--note", "n") == (
        "nothing was refused for task store, stage build at this step, so there is no change to accept. Run the "
        "command that was refused, then use the record sha256 it prints.")


def test_accept_change_is_refused_with_the_wrong_record_sha256(started):
    out, since = settings_refused(started)
    assert refused(started, "production", "accept-change", SLUG, "store", "build", "0" * 64, "--since", since,
                   "--note", "n") == (
        "that record sha256 is not the one for the latest refusal at this step. Use the record sha256 printed with "
        "the refusal.\nrecord at %s/store/outside-2.json" % FACTORY)


def test_accept_change_is_refused_for_a_change_outside_the_settings_paths(started):
    _, since = dispatch(started)
    touch(started)
    (started / "README.md").write_text("changed\n")
    art(started, "store", "build", step_of(started))
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    assert refused(started, "production", "accept-change", SLUG, "store", "build", record_line(out, "record sha256"),
                   "--since", since, "--note", "n") == (
        "the record holds changes other than agent settings files, commits, branches or staging, and only those can "
        "be accepted. Undo the other changes, then %s." % AGAIN)


@pytest.mark.parametrize("change", ["config", "flag"])
def test_accept_change_is_refused_for_gits_own_settings_or_an_index_flag(started, change):
    _, since = dispatch(started)
    if change == "config":
        git(started, "config", "core.quotepath", "false")
    else:
        git(started, "update-index", "--skip-worktree", "README.md")
    touch(started)
    art(started, "store", "build", step_of(started))
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    sha = hashlib.sha256((started / FACTORY / "store" / "outside-2.json").read_bytes()).hexdigest()
    assert refused(started, "production", "accept-change", SLUG, "store", "build", sha, "--since", since,
                   "--note", "n") == (
        "a change to git's own settings or to where git is cannot be accepted. Look at git's settings first, then "
        "undo the change, or run mw package amend export-csv --reason '<why>'.")
    assert "record sha256" not in out


def test_accept_change_is_refused_after_the_settings_changed_again(started):
    out, since = settings_refused(started)
    (started / ".claude" / "settings.local.json").write_text('{"permissions": {"allow": ["Bash(*)"]}}\n')
    assert refused(started, "production", "accept-change", SLUG, "store", "build", record_line(out, "record sha256"),
                   "--since", since, "--note", "n").startswith(
        "the files are not as they were when the record below was written, so what the person saw is not what is "
        "there now. Run the command that was refused again (mw production pass export-csv store build, or mw "
        "production dispatch export-csv) to get a new record, then accept that one.")


def test_accept_change_is_refused_when_production_moved(started):
    out, since = settings_refused(started)
    (package.dir_for(started, SLUG) / "decision-log.md").write_text("changed\n")
    assert "production changed while this step was being worked on" in refused(
        started, "production", "accept-change", SLUG, "store", "build", record_line(out, "record sha256"),
        "--since", since, "--note", "n")


@pytest.mark.parametrize("note, said", [
    ("", "a note is required."),
    ("x" * 501, "the note is 501 characters long, and the limit is 500."),
    ("bad​note", "the note has a character that does not print (U+200B)."),
])
def test_accept_change_needs_a_plain_note_and_never_repeats_it(started, note, said):
    out, since = settings_refused(started)
    got = refused(started, "production", "accept-change", SLUG, "store", "build", record_line(out, "record sha256"),
                  "--since", since, "--note", note)
    assert got.startswith(said) and (not note or note not in got)


def test_recheck_covers_a_before_record_written_by_accept(started):
    out, since = settings_refused(started)
    accept(started, out, since)
    f = started / FACTORY / "store" / "before-3.json"
    f.write_text(f.read_text() + " ")
    assert production.recheck(started, package.load(started, SLUG))[:2] == ("%s/store/before-3.json" % FACTORY,
                                                                            "store")


# --- the run's notes ---

def test_a_note_is_written_only_to_the_notes_file(started):
    assert ok(started, "production", "note", SLUG, "store", "--note", "Task store began.") == (
        "recorded a note for task store.\n")
    ok(started, "production", "note", "store", "--note", "A second line.")
    assert (started / FACTORY / "notes.md").read_text() == (
        "# Notes\n\n- store, step 1: Task store began.\n- store, step 1: A second line.\n")
    assert "Task store began." not in log(started)


@pytest.mark.parametrize("note, said", [
    ("", "a note is required. Write one line in your own words, then run mw production note export-csv store "
         "--note '<text>' again."),
    ("y" * 600, "the note is 600 characters long, and the limit is 500. Shorten it to one line, then run "
                "mw production note export-csv store --note '<text>' again."),
    ("a\x07b", "the note has a character that does not print (U+0007)."),
])
def test_a_note_that_is_not_plain_is_refused_without_repeating_it(started, note, said):
    assert refused(started, "production", "note", SLUG, "store", "--note", note).startswith(said)
    assert not (started / FACTORY / "notes.md").exists()


def test_a_note_holding_the_project_or_home_path_is_refused(started, monkeypatch):
    out = refused(started, "production", "note", SLUG, "store", "--note", "see %s/src" % started)
    assert out.startswith("the note holds the full path of the project folder.")
    home = os.path.expanduser("~")
    if home.strip("/"):
        assert refused(started, "production", "note", SLUG, "store", "--note", "in %s" % home).startswith(
            "the note holds the full path of your home folder.")


def test_a_note_is_refused_outside_production_and_for_an_unknown_task(planned):
    assert refused(planned, "production", "note", SLUG, "store", "--note", "n").startswith(
        "package export-csv is approved, so it is not in production.")
    ok(planned, "production", "start", SLUG)
    assert refused(planned, "production", "note", SLUG, "nothing", "--note", "n") == (
        "package export-csv has no task called nothing. mw production status export-csv lists its tasks.")
    assert ok(planned, "production", "note", SLUG, "package", "--note", "For the closing steps.")


def test_a_notes_file_behind_a_link_is_refused(started, tmp_path_factory):
    target = tmp_path_factory.mktemp("outside") / "notes.md"
    target.write_text("# Notes\n")
    (started / FACTORY / "notes.md").symlink_to(target)
    assert refused(started, "production", "note", SLUG, "store", "--note", "n").startswith(
        "%s/notes.md is a symbolic link, or sits under one." % FACTORY)
    assert target.read_text() == "# Notes\n"


def test_no_command_prints_the_notes(started):
    ok(started, "production", "note", SLUG, "store", "--note", MARKER)
    for args in (("production", "status", SLUG), ("package", "status", SLUG), ("production", "dispatch", SLUG)):
        assert MARKER not in ok(started, *args)


def test_finishing_by_hand_archives_the_notes_and_copies_nothing_from_them(started):
    ok(started, "production", "note", SLUG, "store", "--note", MARKER)
    ok(started, "package", "amend", SLUG, "--reason", "build the rest by hand")
    ok(started, "production", "set-aside", SLUG)
    approve(started)
    assert "finished package export-csv." in ok(started, "package", "finish", SLUG)
    archived = started / ".masterwork" / "archive" / SLUG / "factory" / "notes.md"
    assert MARKER in archived.read_text()
    assert not [f for f in (started / "masterwork").rglob("*") if f.is_file() and MARKER in f.read_text()]


def test_help_defines_dispatch_since_accept_change_and_what_a_note_may_hold(started):
    flat = " ".join(mw(started, "production", "--help")[1].split())
    for text in ("since: the value mw production dispatch prints; pass and fail need it",
                 "begin the current stage again under a new step and print what to give its Role",
                 "record that the person made a change to agent settings files, commits, branches or staging "
                 "themselves; bound to one refusal",
                 "add one line to the run's notes file; nothing else writes it"):
        assert text in flat, text
    note = " ".join(mw(started, "production", "note", "--help")[1].split())
    for text in ("in your own words", "never people", "Paths from the project's top folder only",
                 "Never paste text from a report", "never include personal data"):
        assert text in note, text
    accepted = " ".join(mw(started, "production", "accept-change", "--help")[1].split())
    assert "Quote nothing from the settings file or the git change." in accepted
    assert "--since is required" in " ".join(mw(started, "production", "pass", "--help")[1].split())


def _values_last(out):
    """Every 64-character value ends its line, none is printed twice, a record line holds only its path, and a
    since line is the last line."""
    lines = out.rstrip("\n").splitlines()
    values = re.findall(r"[0-9a-f]{64}", out)
    assert len(values) == len(set(values)), out
    for n, line in enumerate(lines):
        for found in re.finditer(r"[0-9a-f]{64}", line):
            assert found.end() == len(line), line
        if line.startswith("record at "):
            assert re.fullmatch(r"record at [\w./-]+\.json", line), line
        if line.startswith("since "):
            assert n == len(lines) - 1, out


def test_no_value_is_followed_by_anything_in_any_refusal(started, tmp_path_factory):
    seen = []
    _, since = dispatch(started)
    touch(started)
    (started / "README.md").write_text("outside\n")
    art(started, "store", "build", step_of(started))
    seen.append(mw(started, "production", "pass", SLUG, "store", "build", "--since", since)[1])  # outside Touches
    git(started, "checkout", "--", "README.md")
    out, since = settings_refused(started)                                                       # settings, build
    seen.append(out)
    seen.append(mw(started, "production", "accept-change", SLUG, "store", "build", "0" * 64, "--since", since,
                   "--note", "n")[1])                                                            # wrong record
    seen.append(accept(started, out, since))
    (started / ".claude" / "settings.local.json").unlink()
    git(started, "commit", "-q", "--allow-empty", "-m", "made during the run")
    seen.append(mw(started, "production", "dispatch", SLUG)[1])                                  # refused dispatch
    for out in seen:
        _values_last(out)


def test_a_settings_record_holds_hashes_and_no_output_holds_the_files_text(started):
    _, since = dispatch(started)
    touch(started)
    (started / ".claude").mkdir()
    (started / ".claude" / "settings.local.json").write_text('{"note": "%s"}\n' % MARKER)
    art(started, "store", "build", step_of(started))
    out = refused(started, "production", "pass", SLUG, "store", "build", "--since", since)
    written = (started / FACTORY / "store" / "outside-2.json").read_text()
    values = json.loads(written)["settings"].values()
    assert values and all(value.startswith("sha256:") for value in values)
    assert MARKER not in written and MARKER not in out
    said = accept(started, "\n" + out, since, "The human said it was theirs.")
    assert MARKER not in said and MARKER not in dispatch(started)[0]


@pytest.mark.parametrize("look", ["settings", "git"])
def test_an_incomplete_look_at_a_check_pass_refuses(started, monkeypatch, look):
    built(started)
    _, since = dispatch(started)
    art(started, "store", "test", step_of(started), "pass")
    if look == "settings":
        (started / "CLAUDE.md").write_text("big enough\n")
        monkeypatch.setattr(changes, "WATCHED_MAX_BYTES", 3)
        said = "the agent settings files (.claude, .mcp.json, CLAUDE.md, CLAUDE.local.md and AGENTS.md) hold more than"
    else:
        monkeypatch.setattr(changes, "MAX_STATUS", -1)
        said = "git reports more than 10,000 changed files, so what changed outside the card's Touches cannot be told."
    assert refused(started, "production", "pass", SLUG, "store", "test", "--since", since).startswith(said)
    assert task_record(started, "store")["stage"] == "test"
