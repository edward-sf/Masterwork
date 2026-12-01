"""Production state: tasks one at a time in plan order, stage by stage, and every move the rules forbid."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import pytest

from conftest import card, cards, git, git_state, run_mw
from masterwork import (GuardError, MasterworkError, escalation, finish, frontmatter, package, plan, production,
                        screening, state, yamlsub)

FIXTURE = Path(__file__).parent / "fixtures" / "roster.json"
SLUG = "export-csv"
MARKER = "zzmarkerzz"
FACTORY = ".masterwork/packages/export-csv/factory"
ANSWER = ("mw production answer export-csv package human-approval approve|reject "
          "--note '<what was asked and answered>'")
PLAN = """---
schema_version: 1
tasks:
  - id: store
    format: standard
    depends_on: []
  - id: api
    format: standard
    depends_on: [store]
---
# Production plan

An overview in prose, which mw never repeats. %s

""" % MARKER + cards("store", "api")
THREE = PLAN.replace("---\n# Production", "  - id: docs\n    format: standard\n---\n# Production") + "\n" + card("docs")


@pytest.fixture(autouse=True)
def _roster(monkeypatch):
    monkeypatch.setattr(escalation, "ROSTER_PATH", FIXTURE)


def mw(root, *args):
    """Run mw and hold every output to the rules for all output: plain ASCII lines, and no absolute path."""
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


def approve(root, slug=SLUG):
    if package.load(root, slug).state == "draft":
        state.advance(root, slug, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        if package.load(root, slug).screening[role] == "pending":
            screening.record(root, slug, role, "clear", "ok")
    state.advance(root, slug, "approved")


def write_plan(root, text=PLAN, slug=SLUG):
    f = package.dir_for(root, slug) / "production-plan.md"
    f.write_text(text, encoding="utf-8")
    return f


def where(task, stage):
    return "%s/%s/%s.md" % (FACTORY, task, stage)


def art(root, task, stage, step, outcome=None, body="What was done.\n", extra=""):
    f = root / where(task, stage)
    f.parent.mkdir(parents=True, exist_ok=True)
    head = "---\ntask: %s\nstage: %s\nstep: %s\n" % (task, stage, step)
    if outcome is not None:
        head += "outcome: %s\n" % outcome
    f.write_text(head + extra + "---\n" + body, encoding="utf-8")
    return f


def record(root, slug=SLUG):
    return package.load(root, slug).production


def task_record(root, task):
    return next(t for t in record(root)["tasks"] if t["id"] == task)


def active(root):
    """The (task, stage) in progress, checked against the two rules that must always hold."""
    tasks = record(root)["tasks"]
    running = [(t["id"], t["stage"]) for t in tasks if t["stage"] not in ("waiting", "done")]
    assert len(running) <= 1, running  # one task at a time
    found = plan.load(root, SLUG)
    done = {t["id"] for t in tasks if t["stage"] == "done"}
    for task_id, _ in running:
        if task_id != "package":
            assert set(found.task(task_id).depends_on) <= done  # never before the tasks it depends on
        else:
            assert {t.id for t in found.tasks} <= done
    return running[0] if running else None


def do(root, task, stage, outcome=None, command="pass"):
    """Write the current stage's file and pass (or fail) it."""
    step = task_record(root, task)["step"]
    art(root, task, stage, step, outcome)
    out = ok(root, "production", command, SLUG, task, stage)
    active(root)
    return out


def run_task(root, task):
    do(root, task, "build")
    do(root, task, "test", "pass")
    return do(root, task, "review", "pass")


@pytest.fixture
def planned(feature_pkg):
    """An approved package with a two-task plan, not started."""
    write_plan(feature_pkg)
    approve(feature_pkg)
    return feature_pkg


@pytest.fixture
def started(planned):
    ok(planned, "production", "start", SLUG)
    return planned


@pytest.fixture
def at_gate(started):
    """Both tasks done and the final review passed: waiting for the final approval, at step 8."""
    run_task(started, "store")
    run_task(started, "api")
    do(started, "package", "package-review", "pass")
    return started


@pytest.fixture
def complete(at_gate):
    ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Asked; yes.")
    return at_gate


def log(root, slug=SLUG):
    return (package.dir_for(root, slug) / "decision-log.md").read_text(encoding="utf-8")


# --- starting ---

def test_start_moves_an_approved_package_with_a_plan_into_production(planned):
    assert ok(planned, "production", "start", SLUG) == (
        "started production for package export-csv (2 tasks, then the final checks). "
        "Now: task store, stage build, step 1, file at %s\n" % where("store", "build"))
    m = package.load(planned, SLUG)
    assert (m.state, m.last_step) == ("in-production", 1)
    assert m.production == {
        "tasks": [{"id": "store", "format": "standard", "stage": "build", "attempt": 1, "step": 1, "passed": {}},
                  {"id": "api", "format": "standard", "stage": "waiting", "attempt": 1, "step": None, "passed": {}},
                  {"id": "package", "format": "closing", "stage": "waiting", "attempt": 1, "step": None,
                   "passed": {}}],
        "gates": []}
    assert log(planned).endswith("\nProduction — started — 2 tasks\n")
    assert active(planned) == ("store", "build")


def test_the_package_name_is_optional_for_production_commands(planned):
    assert package.current(planned) == SLUG
    assert ok(planned, "production", "start").startswith("started production for package export-csv")
    art(planned, "store", "build", 1)
    assert ok(planned, "production", "pass", "store", "build").startswith("passed store/build.")
    assert ok(planned, "production", "status").startswith("package export-csv: in production")


@pytest.mark.parametrize("reached", ["draft", "shaping"])
def test_start_is_refused_before_approval(feature_pkg, reached):
    write_plan(feature_pkg)
    if reached == "shaping":
        state.advance(feature_pkg, SLUG, "shaping")
    assert refused(feature_pkg, "production", "start", SLUG) == (
        "package export-csv is %s; production starts only from an approved package. Get the spec approved first."
        % reached)


def test_start_is_refused_when_already_in_production(started):
    assert refused(started, "production", "start", SLUG) == (
        "package export-csv is already in production. See where it stands with mw production status export-csv.")


def test_start_is_refused_without_a_plan(feature_pkg):
    approve(feature_pkg)
    assert refused(feature_pkg, "production", "start", SLUG) == (
        "package export-csv has no production plan. To run one, amend the package, write "
        ".masterwork/packages/export-csv/production-plan.md, and get the spec approved again.")


def test_start_is_refused_when_the_spec_changed_since_approval(planned):
    (package.dir_for(planned, SLUG) / "spec.md").write_text("different\n")
    assert refused(planned, "production", "start", SLUG) == (
        "spec.md changed since approval: amend the package with mw package amend export-csv --reason '<why>'")


def test_a_plan_added_after_an_approval_without_one_cannot_be_started(feature_pkg):
    approve(feature_pkg)
    write_plan(feature_pkg)
    assert refused(feature_pkg, "production", "start", SLUG).startswith(
        "production-plan.md was not there when the spec was approved, so it was added afterwards. Remove it, or ")
    assert package.load(feature_pkg, SLUG).state == "approved"


def test_start_is_refused_when_the_plan_changed_or_went_since_approval(planned):
    f = package.dir_for(planned, SLUG) / "production-plan.md"
    f.write_text(THREE)
    assert refused(planned, "production", "start", SLUG).startswith(
        "production-plan.md changed since the spec was approved. Put it back as it was, or amend the package")
    f.unlink()
    assert refused(planned, "production", "start", SLUG).startswith(
        "production-plan.md was there when the spec was approved, but it is gone.")


def test_start_is_refused_while_an_escalation_is_open(planned):
    m = package.load(planned, SLUG)  # none can be opened once approved, so this is one left by a direct edit
    m.escalations = [package.Escalation("E-001", "internal", ["technical-architect"], ["canon:ARCHITECTURE.md"],
                                        "q")]
    package.save(planned, m)
    assert refused(planned, "production", "start", SLUG) == (
        "open escalation E-001 must be settled before production can start. See it with "
        "mw package status export-csv.")


# --- a run from start to finish ---

def test_each_stage_passes_with_its_file_and_the_next_position_is_printed(started):
    assert do(started, "store", "build") == (
        "passed store/build. Now: task store, stage test, step 2, file at %s\n" % where("store", "test"))
    assert do(started, "store", "test", "pass") == (
        "passed store/test. Now: task store, stage review, step 3, file at %s\n" % where("store", "review"))
    assert do(started, "store", "review", "pass") == (
        "passed store/review; task store is done. Now: task api, stage build, step 4, file at %s\n"
        % where("api", "build"))
    do(started, "api", "build")
    do(started, "api", "test", "pass")
    assert do(started, "api", "review", "pass") == (
        "passed api/review; task api is done, the last task. Now: task package, stage package-review, step 7, "
        "file at %s\n" % where("package", "package-review"))
    assert do(started, "package", "package-review", "pass") == (
        "passed package/package-review. Now: task package, stage human-approval, step 8; waiting for a person's "
        "answer: %s\n" % ANSWER)
    assert ok(started, "production", "answer", SLUG, "package", "human-approval", "approve",
              "--note", "Asked whether to accept the build; the human said yes.") == (
        "recorded G-001: approved package/human-approval. Production is complete for package export-csv; "
        "finish it with mw package finish export-csv.\n")
    m = package.load(started, SLUG)
    assert m.state == "in-production" and production.is_complete(m) and m.last_step == 8
    assert active(started) is None


def test_passing_a_stage_records_the_hash_of_its_file(started):
    f = art(started, "store", "build", 1)
    ok(started, "production", "pass", SLUG, "store", "build")
    assert task_record(started, "store")["passed"] == {"build": hashlib.sha256(f.read_bytes()).hexdigest()}


def test_the_record_holds_only_identifiers_counters_and_hashes(complete):
    m = package.load(complete, SLUG)
    assert m.production["gates"] == [{"id": "G-001", "task": "package", "stage": "human-approval", "step": 8,
                                      "outcome": "approved"}]
    for task in m.production["tasks"]:
        assert set(task) == {"id", "format", "stage", "attempt", "step", "passed"}
        assert task["stage"] == "done" and all(re.fullmatch("[0-9a-f]{64}", h) for h in task["passed"].values())
    assert sorted(task_record(complete, "store")["passed"]) == ["build", "review", "test"]
    assert sorted(task_record(complete, "package")["passed"]) == ["package-review"]


def test_the_record_survives_a_dump_and_a_load(complete):
    m = package.load(complete, SLUG)
    assert yamlsub.load(yamlsub.dump({"production": m.production}), "x") == {"production": m.production}
    package.save(complete, m)
    assert package.load(complete, SLUG) == m


def test_a_run_changes_nothing_in_git(planned):
    git(planned, "add", "-A")
    before = git_state(planned), git(planned, "status", "--porcelain")
    ok(planned, "production", "start", SLUG)
    run_task(planned, "store")
    do(planned, "api", "build")
    do(planned, "api", "test", "fail", command="fail")
    ok(planned, "production", "status", SLUG)
    assert (git_state(planned), git(planned, "status", "--porcelain")) == before


# --- a check that fails ---

def test_a_failed_check_goes_back_and_the_work_is_redone_under_a_new_step(started):
    do(started, "store", "build")
    failing = art(started, "store", "test", 2, "fail")
    assert ok(started, "production", "fail", SLUG, "store", "test") == (
        "recorded failure of store/test; back to build, attempt 2. Now: task store, stage build, step 3, "
        "file at %s\n" % where("store", "build"))
    assert task_record(started, "store") == {"id": "store", "format": "standard", "stage": "build", "attempt": 2,
                                             "step": 3, "passed": {}}
    assert log(started).endswith("\nProduction — store/test: failed — step 2, attempt 1, file sha256 %s\n"
                                 % hashlib.sha256(failing.read_bytes()).hexdigest())
    # the build file accepted in attempt 1 is still there, written for step 1
    assert refused(started, "production", "pass", SLUG, "store", "build") == (
        "%s is for a different step; this stage began at step 3. A file left from an earlier attempt cannot be "
        "reused: rewrite it for step 3, then run the command again." % where("store", "build"))


def test_a_failed_review_clears_the_stages_from_build_on(started):
    do(started, "store", "build")
    do(started, "store", "test", "pass")
    do(started, "store", "review", "fail", command="fail")
    assert task_record(started, "store")["passed"] == {} and active(started) == ("store", "build")


# --- the final review and the final approval send tasks back ---

def test_a_failed_final_review_reopens_the_named_tasks_and_everything_that_depends_on_them(at_gate):
    # go back from the gate first, so this starts from a failed final review
    ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "api")
    run_task(at_gate, "api")
    art(at_gate, "package", "package-review", task_record(at_gate, "package")["step"], "fail")
    step = package.load(at_gate, SLUG).last_step
    assert ok(at_gate, "production", "fail", SLUG, "package", "package-review", "--reopen", "store") == (
        "recorded failure of package/package-review; reopened store, api. Now: task store, stage build, "
        "step %d, file at %s\n" % (step + 1, where("store", "build")))
    assert [(t["id"], t["stage"], t["attempt"], t["passed"]) for t in record(at_gate)["tasks"]] == [
        ("store", "build", 2, {}), ("api", "waiting", 3, {}), ("package", "waiting", 3, {})]
    assert log(at_gate).endswith("\nProduction — reopened store, api — the final review failed\n")
    assert active(at_gate) == ("store", "build")


def test_reopening_a_task_nothing_depends_on_leaves_the_others_done(tmp_path, feature_pkg):
    write_plan(feature_pkg, THREE)
    approve(feature_pkg)
    ok(feature_pkg, "production", "start", SLUG)
    for task in ("store", "api", "docs"):
        run_task(feature_pkg, task)
    art(feature_pkg, "package", "package-review", 10, "fail")
    assert ok(feature_pkg, "production", "fail", SLUG, "package", "package-review", "--reopen", "docs,store") == (
        "recorded failure of package/package-review; reopened store, api, docs. Now: task store, stage build, "
        "step 11, file at %s\n" % where("store", "build"))
    for task in ("store", "api", "docs"):
        run_task(feature_pkg, task)
    art(feature_pkg, "package", "package-review", task_record(feature_pkg, "package")["step"], "fail")
    out = ok(feature_pkg, "production", "fail", SLUG, "package", "package-review", "--reopen", "docs")
    assert "reopened docs. Now: task docs, stage build" in out
    assert [t["stage"] for t in record(feature_pkg)["tasks"]] == ["done", "done", "build", "waiting"]
    run_task(feature_pkg, "docs")
    assert active(feature_pkg) == ("package", "package-review")


def test_rejecting_the_final_approval_reopens_tasks_and_the_gate_needs_a_new_answer(at_gate):
    assert ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject",
              "--note", "Asked; the human wants the api redone.", "--reopen", "api") == (
        "recorded G-001: rejected package/human-approval; reopened api. Now: task api, stage build, step 9, "
        "file at %s\n" % where("api", "build"))
    assert log(at_gate).endswith("\nProduction — reopened api — the final approval was rejected\n")
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
                   "--note", "again") == (
        "package export-csv is at api/build, not package/human-approval. Run the command for api/build first; "
        "mw production status export-csv shows where it stands.")
    run_task(at_gate, "api")
    do(at_gate, "package", "package-review", "pass")
    # the earlier answer was for step 8; the gate is entered again under a new step and waits again
    assert active(at_gate) == ("package", "human-approval")
    assert not production.is_complete(package.load(at_gate, SLUG))
    out = ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes now.")
    assert out.startswith("recorded G-002: approved package/human-approval.")
    assert [(g["id"], g["step"], g["outcome"]) for g in record(at_gate)["gates"]] == [
        ("G-001", 8, "rejected"), ("G-002", 13, "approved")]


@pytest.mark.parametrize("command", [
    ("fail", SLUG, "package", "package-review"),
    ("answer", SLUG, "package", "human-approval", "reject", "--note", "No."),
])
def test_sending_the_final_checks_back_must_say_which_tasks_to_redo(at_gate, command):
    if command[0] == "fail":
        ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
           "--reopen", "api")
        run_task(at_gate, "api")
        art(at_gate, "package", "package-review", task_record(at_gate, "package")["step"], "fail")
        assert refused(at_gate, "production", *command) == (
            "package/package-review is the final review, so a failure must say which tasks to redo. Add "
            "--reopen <task-ids>, comma-separated; tasks that depend on them are redone too.")
    else:
        assert refused(at_gate, "production", *command) == (
            "rejecting the final approval must say which tasks to redo. Add --reopen <task-ids>, "
            "comma-separated; tasks that depend on them are redone too.")


def test_reopen_applies_only_to_the_final_checks(started):
    do(started, "store", "build")
    art(started, "store", "test", 2, "fail")
    assert refused(started, "production", "fail", SLUG, "store", "test", "--reopen", "store") == (
        "--reopen applies only to the final review. A failed store/test goes back to build by itself.")


def test_approving_takes_no_reopen(at_gate):
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.",
                   "--reopen", "api") == (
        "--reopen applies only when the final approval is rejected. Remove it, then run the command again.")


@pytest.mark.parametrize("word", ["nosuch", MARKER, "Not A Task!", "package", ""])
def test_reopen_refuses_an_unknown_task_without_repeating_the_word(at_gate, word):
    out = refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
                  "--reopen", "api," + word if word else ",")
    assert out == ("--reopen names something that is not a task of this plan. mw production status export-csv "
                   "lists the tasks.")
    assert active(at_gate) == ("package", "human-approval") and record(at_gate)["gates"] == []


# --- which stage ---

def test_only_the_current_stage_can_be_passed(started):
    art(started, "store", "test", 1, "pass")
    assert refused(started, "production", "pass", SLUG, "store", "test") == (
        "package export-csv is at store/build, not store/test. Run the command for store/build first; "
        "mw production status export-csv shows where it stands.")
    art(started, "api", "build", 1)
    assert refused(started, "production", "pass", SLUG, "api", "build").startswith(
        "package export-csv is at store/build, not api/build.")


def test_an_unknown_task_or_stage_is_refused(started):
    assert refused(started, "production", "pass", SLUG, "nosuch", "build") == (
        "package export-csv has no task called nosuch. mw production status export-csv lists its tasks.")
    assert refused(started, "production", "pass", SLUG, "store", "deploy") == (
        "task store has no stage called deploy; its stages are build, test, review. Use one of those.")
    assert refused(started, "production", "pass", SLUG, "package", "build") == (
        "task package has no stage called build; its stages are package-review, human-approval. Use one of "
        "those.")


def test_a_task_or_stage_word_that_is_not_an_id_is_not_repeated(started):
    assert refused(started, "production", "pass", SLUG, "No Such Task", "build") == (
        "package export-csv has no task by that name. mw production status export-csv lists its tasks.")
    assert refused(started, "production", "pass", SLUG, "store", "Do It Now") == (
        "task store has no stage by that name; its stages are build, test, review. Use one of those.")


@pytest.mark.parametrize("reached, hint", [
    ("draft", "Production begins after the spec is approved."),
    ("shaping", "Production begins after the spec is approved."),
    ("approved", "It has no production plan to run."),
    ("planned", "Start it with mw production start export-csv."),
])
def test_stage_commands_are_refused_outside_production(feature_pkg, reached, hint):
    if reached == "planned":
        write_plan(feature_pkg)
    if reached == "shaping":
        state.advance(feature_pkg, SLUG, "shaping")
    if reached in ("approved", "planned"):
        approve(feature_pkg)
    shown = package.load(feature_pkg, SLUG).state
    for command in (("pass", SLUG, "store", "build"), ("fail", SLUG, "store", "test"),
                    ("answer", SLUG, "package", "human-approval", "approve", "--note", "n")):
        assert refused(feature_pkg, "production", *command) == (
            "package export-csv is %s, so it is not in production. %s" % (shown, hint))


def test_a_work_stage_cannot_fail(started):
    art(started, "store", "build", 1)
    assert refused(started, "production", "fail", SLUG, "store", "build") == (
        "store/build is a work stage and cannot fail. Redo the work and pass it when it is right.")


def test_a_task_cannot_begin_before_the_tasks_it_depends_on_are_done(started):
    m = package.load(started, SLUG)  # a record only a direct edit could produce
    m.production["tasks"][0].update(stage="waiting", step=None)
    m.production["tasks"][1].update(stage="build", step=1)
    package.save(started, m)
    art(started, "api", "build", 1)
    assert refused(started, "production", "pass", SLUG, "api", "build") == (
        "task api depends on store, which is not done yet. Finish store first.")


@pytest.mark.parametrize("damage", [
    lambda p: p.update(tasks="store"),
    lambda p: p["tasks"][0].update(stage=7),
    lambda p: p["tasks"][0].update(passed=[]),
    lambda p: p["tasks"][0].update(step="one"),
    lambda p: p["tasks"][0].update(attempt=True),
    lambda p: p["tasks"][1].update(stage="build", step=1),  # two tasks at once
    lambda p: p["tasks"].pop(),
    lambda p: p.pop("gates"),
    lambda p: p["gates"].append("G-001"),
    lambda p: p["tasks"][0].update(id=MARKER.upper()),
])
def test_a_record_that_mw_did_not_write_is_an_error(started, damage):
    m = package.load(started, SLUG)
    damage(m.production)
    package.save(started, m)
    art(started, "store", "build", 1)
    for command in (("pass", SLUG, "store", "build"), ("status", SLUG)):
        code, out = mw(started, "production", *command)
        assert (code, out) == (1, "package.md: the production record is not in the form mw writes "
                                  "(package export-csv)\n")


# --- the stage's file ---

def stage_refusal(root, command="pass", task="store", stage="build"):
    return refused(root, "production", command, SLUG, task, stage)


def test_a_stage_cannot_pass_without_its_file(started):
    assert stage_refusal(started) == (
        "store/build cannot be passed yet: its file is missing. Write it at %s, starting with a header that says "
        "task: store, stage: build and step: 1 (and outcome: pass or fail for a check), then a body. Run the "
        "command again." % where("store", "build"))
    assert active(started) == ("store", "build") and task_record(started, "store")["passed"] == {}


def test_a_check_cannot_fail_without_its_file(started):
    do(started, "store", "build")
    assert stage_refusal(started, "fail", "store", "test").startswith(
        "store/test cannot be failed yet: its file is missing. Write it at %s, " % where("store", "test"))


def test_a_file_with_a_header_but_no_body_is_refused(started):
    for body in ("", "  \n\t\n"):
        art(started, "store", "build", 1, body=body)
        assert stage_refusal(started) == (
            "%s has a header but no body. Write what was done or found below the header, then run the command "
            "again." % where("store", "build"))


def test_an_empty_file_or_one_with_no_header_is_refused(started):
    f = started / where("store", "build")
    f.parent.mkdir(parents=True)
    for text in ("", "Just prose, %s\n" % MARKER):
        f.write_text(text)
        assert stage_refusal(started) == (
            "%s has no readable header. Start it with a header that says task: store, stage: build and step: 1, "
            "then a body." % where("store", "build"))


def test_a_header_that_cannot_be_parsed_is_named_by_line_only(started):
    f = started / where("store", "build")
    f.parent.mkdir(parents=True)
    f.write_text("---\ntask: store\nstage: {%s: 1}\n---\nbody\n" % MARKER)
    assert stage_refusal(started) == (
        "%s has no readable header (line 3 could not be read). Start it with a header that says task: store, "
        "stage: build and step: 1, then a body." % where("store", "build"))


@pytest.mark.parametrize("task, stage", [("api", "build"), ("store", "test"), (MARKER, "build")])
def test_a_file_written_for_another_task_or_stage_is_refused(started, task, stage):
    (started / where("store", "build")).parent.mkdir(parents=True)
    (started / where("store", "build")).write_text("---\ntask: %s\nstage: %s\nstep: 1\n---\nbody\n" % (task, stage))
    assert stage_refusal(started) == (
        "the header of %s names a different task or stage. It must say task: store and stage: build."
        % where("store", "build"))


@pytest.mark.parametrize("field, value, kind", [
    ("step", "true", "a whole number"),         # Python counts True as equal to 1
    ("step", "'1'", "a whole number"),
    ("step", "[1]", "a whole number"),
    ("step", None, "a whole number"),
    ("task", "[store]", "plain text"),
    ("task", "7", "plain text"),
    ("stage", "true", "plain text"),
    ("stage", None, "plain text"),
])
def test_a_header_field_of_the_wrong_type_is_refused_by_name(started, field, value, kind):
    values = {"task": "store", "stage": "build", "step": "1"}
    values[field] = value
    f = started / where("store", "build")
    f.parent.mkdir(parents=True)
    f.write_text("---\n%s---\nbody\n" % "".join("%s: %s\n" % kv for kv in values.items() if kv[1] is not None))
    assert stage_refusal(started) == (
        "in the header of %s, %s must be %s. This stage needs task: store, stage: build and step: 1. Fix the file, "
        "then run the command again." % (where("store", "build"), field, kind))
    assert active(started) == ("store", "build")


def test_a_check_needs_an_outcome_that_matches_the_command(started):
    do(started, "store", "build")
    path = where("store", "test")
    for outcome in (None, "maybe", MARKER):
        art(started, "store", "test", 2, outcome)
        for command in ("pass", "fail"):
            assert stage_refusal(started, command, "store", "test") == (
                "the header of %s must say outcome: pass or outcome: fail." % path)
    art(started, "store", "test", 2, "true")
    assert stage_refusal(started, "pass", "store", "test") == (
        "in the header of %s, outcome must be plain text. This stage needs task: store, stage: test and step: 2. "
        "Fix the file, then run the command again." % path)
    art(started, "store", "test", 2, "fail")
    assert stage_refusal(started, "pass", "store", "test") == (
        "%s records outcome fail, so the stage cannot pass. If the check failed, run mw production fail "
        "export-csv store test. If it passed, correct the outcome in the file to pass." % path)
    art(started, "store", "test", 2, "pass")
    assert stage_refusal(started, "fail", "store", "test") == (
        "%s records outcome pass, so the stage cannot fail. If the check passed, run mw production pass "
        "export-csv store test. If it failed, correct the outcome in the file to fail." % path)
    assert active(started) == ("store", "test")


def test_a_work_stage_ignores_an_outcome(started):
    art(started, "store", "build", 1, "fail")
    assert do(started, "store", "build").startswith("passed store/build.")


@pytest.mark.parametrize("where_link", ["file", "dangling", "task-folder", "factory", "package-folder"])
def test_a_file_reached_through_a_link_is_refused_and_never_read(started, tmp_path_factory, where_link):
    outside = tmp_path_factory.mktemp("outside")
    good = "---\ntask: store\nstage: build\nstep: 1\n---\nbody\n"
    pdir = package.dir_for(started, SLUG)
    if where_link == "file":
        (outside / "build.md").write_text(good)
        (pdir / "factory" / "store").mkdir(parents=True)
        (pdir / "factory" / "store" / "build.md").symlink_to(outside / "build.md")
    elif where_link == "dangling":
        (pdir / "factory" / "store").mkdir(parents=True)
        (pdir / "factory" / "store" / "build.md").symlink_to(outside / "nothing-here")
    elif where_link == "task-folder":
        (outside / "build.md").write_text(good)
        (pdir / "factory").mkdir()
        (pdir / "factory" / "store").symlink_to(outside, target_is_directory=True)
    elif where_link == "factory":
        (outside / "store").mkdir()
        (outside / "store" / "build.md").write_text(good)
        (pdir / "factory").symlink_to(outside, target_is_directory=True)
    else:
        (pdir / "factory" / "store").mkdir(parents=True)
        (pdir / "factory" / "store" / "build.md").write_text(good)
        moved = outside / "moved"
        pdir.rename(moved)
        pdir.symlink_to(moved, target_is_directory=True)
    out = stage_refusal(started)
    assert " is a symbolic link, or sits under one, or leads outside the project. Masterwork reads only real " \
           "files inside the project. Replace it with a real file, then run the command again." in out
    assert out.startswith(".masterwork/packages/export-csv/")
    assert task_record(started, "store")["passed"] == {}


def test_a_fifo_at_the_files_path_is_refused_without_blocking(started):
    (started / where("store", "build")).parent.mkdir(parents=True)
    os.mkfifo(str(started / where("store", "build")))
    assert stage_refusal(started) == (
        "%s is not a regular file. Replace it with a text file, then run the command again."
        % where("store", "build"))


def test_a_file_over_256_kib_is_refused(started):
    art(started, "store", "build", 1, body="a" * (256 * 1024))
    assert stage_refusal(started) == (
        "%s is larger than 256 KiB. Shorten it, or keep the detail elsewhere and refer to it, then run the "
        "command again." % where("store", "build"))


def test_a_file_that_is_not_utf8_text_is_refused(started):
    (started / where("store", "build")).parent.mkdir(parents=True)
    (started / where("store", "build")).write_bytes(b"---\ntask: store\nstage: build\nstep: 1\n---\n\xff\xfe\n")
    assert stage_refusal(started) == (
        "%s is not valid UTF-8 text. Save it as plain text, then run the command again." % where("store", "build"))


# --- stages that wait for a person ---

def test_a_gate_cannot_be_passed_or_failed(at_gate):
    assert refused(at_gate, "production", "pass", SLUG, "package", "human-approval") == (
        "package/human-approval waits for a person's answer, so it cannot be passed. Record the answer with %s."
        % ANSWER)
    assert refused(at_gate, "production", "fail", SLUG, "package", "human-approval", "--reopen", "api") == (
        "package/human-approval waits for a person's answer, so it cannot be failed. To reject it, run "
        "mw production answer export-csv package human-approval reject --note '<what was asked and answered>'.")


def test_no_field_in_a_file_can_pass_a_gate(at_gate):
    art(at_gate, "package", "human-approval", 8, "pass", extra="approved: true\nanswer: approve\n")
    before = record(at_gate)
    for command in ("pass", "fail"):
        mw(at_gate, "production", command, SLUG, "package", "human-approval")
    assert record(at_gate) == before and active(at_gate) == ("package", "human-approval")
    assert not production.is_complete(package.load(at_gate, SLUG))


def test_a_stage_that_takes_a_file_cannot_be_answered(started):
    assert refused(started, "production", "answer", SLUG, "store", "build", "approve", "--note", "ok") == (
        "store/build does not wait for a person's answer. It passes with mw production pass export-csv store "
        "build, once its file is in place.")


@pytest.mark.parametrize("word", ["yes", "approved", "pass", MARKER])
def test_the_answer_must_be_approve_or_reject(at_gate, word):
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", word, "--note", "n") == (
        "the answer must be approve or reject. Run %s." % ANSWER)
    assert record(at_gate)["gates"] == []


@pytest.mark.parametrize("note", [None, "", "  \n\t "])
def test_an_answer_needs_a_note(at_gate, note):
    args = () if note is None else ("--note", note)
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", *args) == (
        "a note is required. Write what the person was asked and what they answered, on one line, in your own "
        "words, then run mw production answer export-csv package human-approval approve|reject --note '<...>' "
        "again.")
    assert record(at_gate)["gates"] == [] and "G-001" not in log(at_gate)


def test_a_note_of_500_characters_is_taken_and_501_is_refused_without_repeating_it(at_gate):
    long = (MARKER + " ") * 60
    too_long = (long + "x" * 501)[:501]
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
                   "--note", too_long) == (
        "the note is longer than 500 characters. Shorten it to one line that sums up the question and the answer, "
        "then run the command again.")
    assert record(at_gate)["gates"] == [] and MARKER not in log(at_gate)
    exact = too_long[:500]
    out = ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
             "--note", "  " + exact.replace(" ", " \n ", 3) + "  ")
    assert MARKER not in out and ("- Note: %s\n" % exact) in log(at_gate)


def test_an_answer_is_written_once_in_the_log_as_a_card_and_nowhere_else(at_gate):
    note = "Asked whether to accept; the human said %s." % MARKER
    out = ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
             "--note", "  Asked whether to\naccept;   the human said %s. " % MARKER)
    assert log(at_gate).endswith(
        "\n## G-001: approved package/human-approval\n\n- Task: package\n- Stage: human-approval\n- Step: 8\n"
        "- Outcome: approved\n- Note: %s\n- Recorded by: the session that ran mw, as the person's answer\n"
        "\nProduction — complete\n" % note)
    assert log(at_gate).count(MARKER) == 1 and MARKER not in out
    pdir = package.dir_for(at_gate, SLUG)
    assert MARKER not in (pdir / "package.md").read_text()
    assert MARKER not in ok(at_gate, "production", "status", SLUG) + ok(at_gate, "package", "status", SLUG)


def test_an_answer_cannot_be_given_twice(complete):
    for outcome in ("approve", "reject"):
        assert refused(complete, "production", "answer", SLUG, "package", "human-approval", outcome,
                       "--note", "again", "--reopen", "api") == (
            "production is complete for package export-csv. Finish it with mw package finish export-csv.")
    assert len(record(complete)["gates"]) == 1 and production.is_complete(package.load(complete, SLUG))


@pytest.mark.parametrize("change, what", [
    ("edit", "has changed since it was accepted"),
    ("delete", "is missing"),
    ("link", "is now a symbolic link"),
])
def test_the_final_approval_is_refused_when_an_accepted_file_is_not_as_it_was(at_gate, tmp_path_factory, change,
                                                                                what):
    f = at_gate / where("store", "test")
    kept = f.read_text()
    if change == "edit":
        f.write_text(kept + "one more line\n")
    else:
        f.unlink()
        if change == "link":
            target = tmp_path_factory.mktemp("outside") / "test.md"
            target.write_text(kept)
            f.symlink_to(target)
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
                   "--note", "Yes.") == (
        "%s (task store, stage test) %s, so approving now would cover different work from what was checked. Put "
        "the file back as it was, or reject the final approval and redo the task: mw production answer export-csv "
        "package human-approval reject --note '<why>' --reopen store." % (where("store", "test"), what))
    assert record(at_gate)["gates"] == []
    if f.is_symlink() or f.exists():
        f.unlink()
    f.write_text(kept)
    assert ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.")


def test_rejecting_does_not_need_the_files_to_be_as_they_were(at_gate):
    (at_gate / where("store", "test")).write_text("changed\n")
    assert ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
              "--reopen", "store").startswith("recorded G-001: rejected package/human-approval; reopened store, api.")


# --- the spec and the plan stay as approved ---

@pytest.mark.parametrize("change", ["spec", "plan-edited", "plan-deleted"])
def test_every_stage_command_is_refused_once_the_spec_or_plan_is_not_as_approved(at_gate, change):
    pdir = package.dir_for(at_gate, SLUG)
    if change == "spec":
        (pdir / "spec.md").write_text("different\n")
        expected = "spec.md changed since approval"
    elif change == "plan-edited":
        (pdir / "production-plan.md").write_text(THREE)
        expected = "production-plan.md changed since the spec was approved."
    else:
        (pdir / "production-plan.md").unlink()
        expected = "production-plan.md was there when the spec was approved, but it is gone."
    before = record(at_gate)
    for command in (("pass", SLUG, "package", "human-approval"), ("fail", SLUG, "package", "human-approval"),
                    ("answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.")):
        assert refused(at_gate, "production", *command).startswith(expected)
    assert record(at_gate) == before
    with pytest.raises(GuardError, match=re.escape(expected)):
        finish.finish(at_gate, SLUG)


# --- leaving production ---

def test_amending_from_production_returns_to_shaping_and_resets_the_run(at_gate):
    assert ok(at_gate, "package", "amend", SLUG, "--reason", "the api needs paging") == (
        "package export-csv returned to shaping\n"
        "production was reset; the files in .masterwork/packages/export-csv/factory/ were left where they are.\n")
    m = package.load(at_gate, SLUG)
    assert (m.state, m.approved_spec_sha256, m.approved_plan_sha256, m.production) == ("shaping", None, None, {})
    assert m.last_step == 8  # kept, so nothing left in factory/ can match a later step
    assert m.screening == {"security-engineer": "pending", "privacy-engineer": "pending"}
    assert (at_gate / where("store", "build")).is_file()


def test_amending_an_approved_package_prints_what_it_always_did(planned):
    assert ok(planned, "package", "amend", SLUG, "--reason", "r") == "package export-csv returned to shaping\n"


def test_a_file_from_a_run_before_an_amend_cannot_be_used_after_restarting(at_gate):
    ok(at_gate, "package", "amend", SLUG, "--reason", "again")
    approve(at_gate)
    assert ok(at_gate, "production", "start", SLUG).endswith(
        "Now: task store, stage build, step 9, file at %s\n" % where("store", "build"))
    assert stage_refusal(at_gate).startswith(
        "%s is for a different step; this stage began at step 9." % where("store", "build"))
    assert do(at_gate, "store", "build").startswith("passed store/build. Now: task store, stage test, step 10")


def test_steps_only_ever_go_up(at_gate):
    seen = [8]
    ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "store")
    seen.append(package.load(at_gate, SLUG).last_step)
    do(at_gate, "store", "build")
    do(at_gate, "store", "test", "fail", command="fail")
    seen.append(package.load(at_gate, SLUG).last_step)
    ok(at_gate, "package", "amend", SLUG, "--reason", "again")
    seen.append(package.load(at_gate, SLUG).last_step)
    approve(at_gate)
    ok(at_gate, "production", "start", SLUG)
    seen.append(package.load(at_gate, SLUG).last_step)
    assert seen == sorted(seen) and len(set(seen)) == len(seen) - 1  # the amend itself issues no step


def test_advance_never_enters_or_leaves_production(started):
    for to in ("approved", "finished", "shaping"):
        assert refused(started, "package", "advance", SLUG, to) == (
            "cannot move package export-csv from in-production to %s; allowed next: none (finish it with "
            "mw package finish export-csv once production is complete)" % to)
    assert package.load(started, SLUG).state == "in-production"


def test_shaping_changes_stay_closed_in_production(started):
    assert "is in-production, so shaping changes are closed" in refused(
        started, "screening", "record", SLUG, "security-engineer", "clear", "n")
    assert "is in-production, so shaping changes are closed" in refused(
        started, "escalation", "open", SLUG, "--roles", "security-engineer", "--artifacts", "canon:SECURITY.md",
        "--question", "q")


def test_a_package_in_production_can_be_abandoned(started):
    assert ok(started, "package", "abandon", SLUG) == "abandoned package export-csv\n"
    assert not package.dir_for(started, SLUG).exists()


def test_a_starting_point_can_be_recorded_in_production(started):
    assert ok(started, "canon", "baseline", SLUG, "PRODUCT.md") == "PRODUCT.md: starting point recorded\n"


# --- finishing ---

def test_a_package_in_production_cannot_be_finished_until_the_final_approval(at_gate):
    assert refused(at_gate, "package", "finish", SLUG) == (
        "package export-csv is still in production: task package is at stage human-approval. Finish the run "
        "(mw production status export-csv shows what is left), or amend the package to leave production.")
    assert package.dir_for(at_gate, SLUG).is_dir()


def test_an_approved_package_whose_plan_was_never_run_cannot_be_finished(planned):
    assert refused(planned, "package", "finish", SLUG) == (
        "package export-csv has a production plan that was never run. Run it with mw production start export-csv, "
        "or amend the package, then run mw production set-aside export-csv, to build by hand.")


def test_deleting_the_plan_after_approval_does_not_open_a_way_to_finish(planned):
    (package.dir_for(planned, SLUG) / "production-plan.md").unlink()
    assert refused(planned, "package", "finish", SLUG).startswith(
        "production-plan.md was there when the spec was approved, but it is gone.")
    assert package.dir_for(planned, SLUG).is_dir()


def test_a_plan_added_after_an_approval_without_one_blocks_finishing(feature_pkg):
    approve(feature_pkg)
    write_plan(feature_pkg)
    assert refused(feature_pkg, "package", "finish", SLUG).startswith(
        "production-plan.md was not there when the spec was approved")


def test_a_package_approved_without_a_plan_finishes_as_before(feature_pkg):
    approve(feature_pkg)
    assert ok(feature_pkg, "package", "finish", SLUG) == (
        "finished package export-csv.\nNothing to write; the package is archived.\n")


def test_finishing_after_production_writes_only_the_drafted_documents(complete):
    pdir = package.dir_for(complete, SLUG)
    (pdir / "canon").mkdir()
    (pdir / "canon" / "PRODUCT.md").write_text("# Product\n\nThe drafted document.\n")
    (pdir / "adrs").mkdir()
    (pdir / "adrs" / "01-use-csv.md").write_text(frontmatter.join(
        {"title": "Use CSV", "status": "accepted", "supersedes": []}, "## Context\n\nc\n"))
    assert "finished package export-csv." in ok(complete, "package", "finish", SLUG)
    written = sorted(f.relative_to(complete).as_posix() for f in (complete / "masterwork").rglob("*") if f.is_file())
    assert written == ["masterwork/canon/PRODUCT.md", "masterwork/canon/decisions/0001-use-csv.md",
                       "masterwork/canon/index.md", "masterwork/config.yaml"]
    everything = "".join(f.read_text() for f in (complete / "masterwork").rglob("*") if f.is_file())
    for leaked in (MARKER, "Asked; yes.", "What was done.", "factory/", "G-001"):
        assert leaked not in everything
    archived = complete / ".masterwork" / "archive" / SLUG
    assert frontmatter.split((archived / "package.md").read_text(), "p")[0]["state"] == "finished"
    assert (archived / "factory" / "store" / "build.md").is_file()


@pytest.mark.parametrize("change, what", [
    ("edit", "has changed since it was accepted"),
    ("delete", "is missing"),
    ("link", "is now a symbolic link"),
])
def test_finishing_is_refused_when_an_accepted_file_is_not_as_it_was(complete, tmp_path_factory, change, what):
    f = complete / where("api", "review")
    if change == "edit":
        f.write_text(f.read_text() + "one more line\n")
    else:
        kept = f.read_text()
        f.unlink()
        if change == "link":
            target = tmp_path_factory.mktemp("outside") / "review.md"
            target.write_text(kept)
            f.symlink_to(target)
    assert refused(complete, "package", "finish", SLUG) == (
        "%s (task api, stage review) %s. Put the file back as it was, or amend the package to run production "
        "again." % (where("api", "review"), what))
    assert package.dir_for(complete, SLUG).is_dir()  # nothing was written and the package stays open


# --- looking without changing anything ---

def test_status_names_every_field_of_every_task(started):
    run_task(started, "store")
    do(started, "api", "build")
    out = ok(started, "production", "status", SLUG)
    assert out == (
        "package export-csv: in production, 1 of 2 tasks done\n"
        "  task store, format standard, done, attempt 1\n"
        "  task api, format standard, stage test, attempt 1\n"
        "  task package, format closing, not begun, attempt 1\n"
        "Now: task api, stage test, step 5, file at %s\n" % where("api", "test"))
    for row in out.splitlines()[1:4]:
        assert all(word in row for word in ("task ", "format ", "attempt ")) and (
            "stage " in row or "done" in row or "not begun" in row)


def test_status_at_a_gate_and_when_complete(at_gate):
    assert ok(at_gate, "production", "status", SLUG).splitlines()[-1] == (
        "Now: task package, stage human-approval, step 8; waiting for a person's answer: %s" % ANSWER)
    ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.")
    assert ok(at_gate, "production", "status", SLUG) == (
        "package export-csv: in production, 2 of 2 tasks done\n"
        "  task store, format standard, done, attempt 1\n"
        "  task api, format standard, done, attempt 1\n"
        "  task package, format closing, done, attempt 1\n"
        "answers:\n"
        "  G-001: approved, task package, stage human-approval, step 8\n"
        "Production is complete; finish it with mw package finish export-csv.\n")


def test_status_changes_nothing(at_gate):
    before = {f: f.read_bytes() for f in package.dir_for(at_gate, SLUG).rglob("*") if f.is_file()}
    ok(at_gate, "production", "status", SLUG)
    ok(at_gate, "package", "status", SLUG)
    assert {f: f.read_bytes() for f in package.dir_for(at_gate, SLUG).rglob("*") if f.is_file()} == before


def test_status_never_refuses_a_package_that_is_not_in_production(feature_pkg):
    assert ok(feature_pkg, "production", "status", SLUG) == (
        "package export-csv is not in production (state: draft).\nIt has no production plan.\n")
    write_plan(feature_pkg)
    assert ok(feature_pkg, "production", "status", SLUG) == (
        "package export-csv is not in production (state: draft).\n"
        "Its plan has 2 tasks; production can start once the spec is approved.\n")
    approve(feature_pkg)
    assert ok(feature_pkg, "production", "status", SLUG) == (
        "package export-csv is not in production (state: approved).\n"
        "Its plan has 2 tasks; start it with mw production start export-csv.\n")
    write_plan(feature_pkg, PLAN.replace("format: standard", "format: %s" % MARKER, 1))
    assert ok(feature_pkg, "production", "status", SLUG) == (
        "package export-csv is not in production (state: approved).\n"
        "Its production plan has 1 problem.\n"
        "A plan cannot be changed once the spec is agreed.\n"
        "To fix it, run mw package amend export-csv --reason '<why>'.\n"
        "Then correct the plan, and get the spec agreed again.\n"
        "The problem is:\n"
        "  - task store: its format is not one that is available; the formats available are standard\n")
    write_plan(feature_pkg, PLAN.replace("format: standard", "format: %s" % MARKER))
    assert ok(feature_pkg, "production", "status", SLUG) == (
        "package export-csv is not in production (state: approved).\n"
        "Its production plan has 2 problems.\n"
        "A plan cannot be changed once the spec is agreed.\n"
        "To fix them, run mw package amend export-csv --reason '<why>'.\n"
        "Then correct the plan, and get the spec agreed again.\n"
        "The problems are:\n"
        "  - task store: its format is not one that is available; the formats available are standard\n"
        "  - task api: its format is not one that is available; the formats available are standard\n")


STATUS_HEAD = ("package export-csv is not in production (state: draft).\n"
               "Its production plan cannot be used yet. Fix %s in "
               ".masterwork/packages/export-csv/production-plan.md, then check again with mw production status "
               "export-csv:\n")


def test_status_lists_a_plans_problems_before_approval(feature_pkg, tmp_path_factory):
    f = write_plan(feature_pkg, PLAN.replace(cards("store", "api"), card("store")))
    assert ok(feature_pkg, "production", "status", SLUG) == (
        STATUS_HEAD % "this problem" + '  - task api has no card; add a section headed "## api" for it\n')
    write_plan(feature_pkg, PLAN.replace(cards("store", "api"), "<!-- %s -->\n" % MARKER))
    assert ok(feature_pkg, "production", "status", SLUG) == (
        STATUS_HEAD % "these 3 problems"
        + '  - task store has no card; add a section headed "## store" for it\n'
          '  - task api has no card; add a section headed "## api" for it\n'
          "  - line 15: HTML tag or comment: this line has markup a reader would not see (an HTML tag or comment, "
          "a link, an image, a link definition or a character reference); show such text only inside a fenced "
          "block, or remove it\n")
    write_plan(feature_pkg, PLAN + "<!-- hidden -->\n" * 52)
    out = ok(feature_pkg, "production", "status", SLUG)
    assert out.startswith(STATUS_HEAD % "these 52 problems") and out.count("\n  - ") == 50
    assert out.endswith("\n  and 2 more problems, not listed; fix the ones above, then run the command again\n")
    state.advance(feature_pkg, SLUG, "shaping")
    shaping = STATUS_HEAD.replace("state: draft", "state: shaping") % "this problem"
    write_plan(feature_pkg, "---\nschema_version: 1\ntasks: {%s: 1}\n---\n" % MARKER)
    assert ok(feature_pkg, "production", "status", SLUG) == (
        shaping + "  - line 3 of the header could not be read; fix that line\n")
    f.write_bytes(b"---\n\xff\xfe\n---\n")
    assert ok(feature_pkg, "production", "status", SLUG) == (
        shaping + "  - the file is not valid UTF-8 text; save it as plain text\n")
    f.unlink()
    outside = tmp_path_factory.mktemp("outside") / "plan.md"
    outside.write_text(PLAN)
    f.symlink_to(outside)
    assert ok(feature_pkg, "production", "status", SLUG) == (
        shaping + "  - the file is a symbolic link, or sits under one, or leads outside the project; replace it "
                  "with a real file\n")


def test_package_status_gains_one_line_only_when_there_is_a_plan_or_a_run(feature_pkg):
    plain = ("export-csv: Export to CSV\nstate: %s\nkind: feature\n"
             "screening: security-engineer=%s, privacy-engineer=%s\nopen escalations: 0\namends: none\n")
    assert ok(feature_pkg, "package", "status", SLUG) == plain % ("draft", "pending", "pending")
    write_plan(feature_pkg)  # a plan that is not approved yet adds nothing
    assert ok(feature_pkg, "package", "status", SLUG) == plain % ("draft", "pending", "pending")
    approve(feature_pkg)
    approved = plain % ("approved", "clear", "clear")
    assert ok(feature_pkg, "package", "status", SLUG) == approved + "production: not started (plan has 2 tasks)\n"
    ok(feature_pkg, "production", "start", SLUG)
    run_task(feature_pkg, "store")
    running = plain % ("in-production", "clear", "clear")
    assert ok(feature_pkg, "package", "status", SLUG) == (
        running + "production: 1 of 2 tasks done; now task api, stage build, step 4\n")
    run_task(feature_pkg, "api")
    do(feature_pkg, "package", "package-review", "pass")
    assert ok(feature_pkg, "package", "status", SLUG) == (
        running + "production: 2 of 2 tasks done; now task package, stage human-approval, step 8; waiting for a "
                  "person's answer\n")
    ok(feature_pkg, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.")
    assert ok(feature_pkg, "package", "status", SLUG) == running + "production: complete\n"


def test_package_status_without_a_plan_prints_what_it_always_printed(feature_pkg):
    approve(feature_pkg)
    assert ok(feature_pkg, "package", "status", SLUG) == (
        "export-csv: Export to CSV\nstate: approved\nkind: feature\n"
        "screening: security-engineer=clear, privacy-engineer=clear\nopen escalations: 0\namends: none\n")


# --- nothing read from a file reaches the output ---

def test_text_from_files_never_reaches_any_output(feature_pkg):
    outputs = []

    def say(*args):
        outputs.append(mw(feature_pkg, *args)[1])

    write_plan(feature_pkg, PLAN.replace("schema_version: 1", "schema_version: 1\n%s: %s" % (MARKER, MARKER)))
    say("production", "status", SLUG)
    say("package", "advance", SLUG, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, SLUG, role, "clear", "ok")
    say("package", "advance", SLUG, "approved")  # refused: the plan has a key mw does not use
    write_plan(feature_pkg)
    say("package", "advance", SLUG, "approved")
    say("production", "start", SLUG)
    f = feature_pkg / where("store", "build")
    f.parent.mkdir(parents=True)
    for text in ("---\ntask: %s\nstage: build\nstep: 1\n---\nbody\n",
                 "---\ntask: store\nstage: build\nstep: %s\n---\nbody\n",
                 "---\ntask: store\nstage: build\nstep: 1\n%s: 1\nnote: %s\n---\n",
                 "---\ntask: store\nstage: [%s\n---\nbody\n",
                 "%s\n"):
        f.write_text(text.replace("%s", MARKER))
        say("production", "pass", SLUG, "store", "build")
    art(feature_pkg, "store", "build", 1, body="The body says %s.\n" % MARKER, extra="reviewer: %s\n" % MARKER)
    say("production", "pass", SLUG, "store", "build")
    art(feature_pkg, "store", "test", 2, MARKER)
    say("production", "pass", SLUG, "store", "test")
    art(feature_pkg, "store", "test", 2, "fail", body=MARKER)
    say("production", "fail", SLUG, "store", "test")
    say("production", "status", SLUG)
    say("package", "status", SLUG)
    assert len(outputs) == 15 and all(outputs) and not [o for o in outputs if MARKER in o]
    assert MARKER not in (package.dir_for(feature_pkg, SLUG) / "package.md").read_text()
    assert MARKER not in log(feature_pkg)


def test_text_from_a_plans_body_never_reaches_any_output(feature_pkg):
    """A marker in a heading, a reference, a cited section name, a path, a card's prose, an HTML comment and a
    character reference appears in no output of the commands that read a plan, or of the one that moves it."""
    outputs = []

    def say(*args):
        outputs.append(mw(feature_pkg, *args)[1])

    body = ("## %s\n\n" % MARKER
            + card("store", needs=("`package:spec.md#%s`" % MARKER, "`package:%s/notes.md` %s" % (MARKER, MARKER),
                                   "`canon:%s.md`" % MARKER, "%s" % MARKER),
                   touches=("`/%s`" % MARKER, "`.git/%s`" % MARKER, "`src/%s.py`" % MARKER),
                   task="<!-- %s --> and &%s; here.\n%s" % (MARKER, MARKER, MARKER), done="%s\n===" % MARKER)
            + "### %s\n%s\n\n" % (MARKER, MARKER)
            + card("api", task="Build the part called %s." % MARKER))
    write_plan(feature_pkg, PLAN[:PLAN.index("# Production plan")] + body)
    say("production", "status", SLUG)
    say("package", "status", SLUG)
    say("migrate", "check")
    say("package", "advance", SLUG, "shaping")
    for role in ("security-engineer", "privacy-engineer"):
        screening.record(feature_pkg, SLUG, role, "clear", "ok")
    say("package", "advance", SLUG, "approved")  # refused: the body has problems
    say("production", "start", SLUG)             # refused: not approved
    say("production", "set-aside", SLUG)
    say("production", "status", SLUG)
    assert len(outputs) == 8 and all(outputs) and not [o for o in outputs if MARKER in o]
    assert outputs[0].count("\n  - ") >= 10 and outputs[4].startswith("refused: production-plan.md cannot be used")
    assert MARKER not in (package.dir_for(feature_pkg, SLUG) / "package.md").read_text()
    assert MARKER not in log(feature_pkg)


# --- setting a plan aside ---

ASIDE = ".masterwork/packages/export-csv/production-planner/set-aside-plan-%d.md"
AGAIN = "mw production set-aside export-csv again."


def test_set_aside_moves_the_plan_into_the_planners_folder(feature_pkg):
    f = write_plan(feature_pkg)
    before = f.read_bytes()
    f.chmod(0)  # the plan is moved and never opened, so it need not even be readable
    assert ok(feature_pkg, "production", "set-aside", SLUG) == (
        "set aside the production plan of package export-csv; it is now at %s. The package has no plan.\n"
        % (ASIDE % 1))
    moved = feature_pkg / (ASIDE % 1)
    moved.chmod(0o644)
    assert not f.exists() and moved.read_bytes() == before
    assert log(feature_pkg).endswith("\nProduction \u2014 plan set aside \u2014 moved to %s\n" % (ASIDE % 1))
    assert ok(feature_pkg, "production", "status", SLUG).endswith("It has no production plan.\n")
    approve(feature_pkg)
    assert package.load(feature_pkg, SLUG).approved_plan_sha256 is None


def test_set_aside_works_without_a_name_for_the_current_package(feature_pkg):
    write_plan(feature_pkg)
    state.advance(feature_pkg, SLUG, "shaping")
    assert ok(feature_pkg, "production", "set-aside").startswith("set aside the production plan of package export-csv;")


def test_set_aside_never_replaces_an_earlier_set_aside_plan(feature_pkg, monkeypatch):
    write_plan(feature_pkg, PLAN)
    ok(feature_pkg, "production", "set-aside", SLUG)
    write_plan(feature_pkg, THREE)
    assert (ASIDE % 2) in ok(feature_pkg, "production", "set-aside", SLUG)
    folder = package.dir_for(feature_pkg, SLUG) / "production-planner"
    assert (folder / "set-aside-plan-1.md").read_text() == PLAN and (folder / "set-aside-plan-2.md").read_text() == THREE
    (folder / "set-aside-plan-1.md").unlink()  # a number is not used again while a later one is there
    (folder / "set-aside-plan-7.md").mkdir()
    write_plan(feature_pkg, PLAN)
    assert (ASIDE % 8) in ok(feature_pkg, "production", "set-aside", SLUG)
    f = write_plan(feature_pkg, PLAN)
    monkeypatch.setattr(production, "_unused_number", lambda folder: 2)  # as if another run got there first
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        "%s already exists, so the plan was not moved and nothing was changed. Run mw production set-aside "
        "export-csv again." % (ASIDE % 2))
    assert f.read_text() == PLAN and (folder / "set-aside-plan-2.md").read_text() == THREE


def test_set_aside_is_refused_outside_shaping(planned):
    refusal = ("package export-csv is %s, so its plan cannot be set aside. To set it aside, amend the package with "
               "mw package amend export-csv --reason '<why>', then run " + AGAIN)
    assert refused(planned, "production", "set-aside", SLUG) == refusal % "approved"
    ok(planned, "production", "start", SLUG)
    assert refused(planned, "production", "set-aside", SLUG) == refusal % "in-production"
    assert (package.dir_for(planned, SLUG) / "production-plan.md").is_file()
    assert not (package.dir_for(planned, SLUG) / "production-planner").exists()


def test_set_aside_is_refused_while_a_dangerous_disagreement_is_open(feature_pkg):
    f = write_plan(feature_pkg)
    state.advance(feature_pkg, SLUG, "shaping")
    escalation.open(feature_pkg, SLUG, ["security-engineer"], ["canon:SECURITY.md"], "Is it safe?", [])
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        "dangerous escalation E-001 is open and blocks all shaping until the human's answer is recorded: "
        "mw escalation resolve export-csv E-001 --decision '<the human's answer>'")
    assert f.is_file()


def test_set_aside_is_refused_without_a_plan(feature_pkg):
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        "package export-csv has no production plan, so there is nothing to set aside. A plan would be at "
        ".masterwork/packages/export-csv/production-plan.md.")
    assert not (package.dir_for(feature_pkg, SLUG) / "production-planner").exists()


def test_set_aside_refuses_a_link_and_reads_nothing(feature_pkg, tmp_path_factory):
    link = ("%s is a symbolic link, or sits under one. Masterwork moves only real files inside the project. Replace "
            "it with a real file or folder, then run " + AGAIN)
    pdir = package.dir_for(feature_pkg, SLUG)
    outside = tmp_path_factory.mktemp("outside")
    (outside / "plan.md").write_text(PLAN)
    (pdir / "production-plan.md").symlink_to(outside / "plan.md")
    out = refused(feature_pkg, "production", "set-aside", SLUG)
    assert out == link % ".masterwork/packages/export-csv/production-plan.md" and MARKER not in out
    assert (pdir / "production-plan.md").is_symlink() and (outside / "plan.md").read_text() == PLAN
    (pdir / "production-plan.md").unlink()
    f = write_plan(feature_pkg)
    (pdir / "production-planner").symlink_to(outside, target_is_directory=True)
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        link % ".masterwork/packages/export-csv/production-planner")
    assert f.read_text() == PLAN and sorted(p.name for p in outside.iterdir()) == ["plan.md"]
    (pdir / "production-planner").unlink()
    (pdir / "production-planner").mkdir()
    (pdir / "production-planner" / "set-aside-plan-1.md").symlink_to(outside / "nothing-here")
    assert (ASIDE % 2) in ok(feature_pkg, "production", "set-aside", SLUG)  # a dangling link's number is skipped
    assert not (outside / "nothing-here").exists()


def test_set_aside_refuses_what_is_not_a_regular_file_or_folder(feature_pkg):
    pdir = package.dir_for(feature_pkg, SLUG)
    (pdir / "production-plan.md").mkdir()
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        ".masterwork/packages/export-csv/production-plan.md is not a regular file. Replace it with a text file, "
        "then run " + AGAIN)
    (pdir / "production-plan.md").rmdir()
    f = write_plan(feature_pkg)
    (pdir / "production-planner").write_text("not a folder\n")
    assert refused(feature_pkg, "production", "set-aside", SLUG) == (
        ".masterwork/packages/export-csv/production-planner is not a folder. Replace it with a folder, then run "
        + AGAIN)
    assert f.read_text() == PLAN


def test_after_amend_and_set_aside_the_package_finishes_without_a_plan(planned):
    assert refused(planned, "package", "finish", SLUG).startswith(
        "package export-csv has a production plan that was never run.")
    ok(planned, "package", "amend", SLUG, "--reason", "built by hand")
    ok(planned, "production", "set-aside", SLUG)
    approve(planned)
    assert package.load(planned, SLUG).approved_plan_sha256 is None
    assert ok(planned, "package", "finish", SLUG) == (
        "finished package export-csv.\nNothing to write; the package is archived.\n")
    archived = list((planned / ".masterwork" / "archive").glob("*export-csv*/production-planner/set-aside-plan-1.md"))
    assert len(archived) == 1 and archived[0].read_text() == PLAN  # nothing was deleted


def test_set_aside_changes_nothing_in_git(feature_pkg):
    before = git_state(feature_pkg)
    write_plan(feature_pkg)
    ok(feature_pkg, "production", "set-aside", SLUG)
    assert git_state(feature_pkg) == before


# --- the command line ---

@pytest.mark.parametrize("action, words, shape", [
    ("start", 0, "[<package>]"),
    ("pass", 2, "[<package>] <task> <stage>"),
    ("fail", 2, "[<package>] <task> <stage>"),
    ("answer", 3, "[<package>] <task> <stage> <approve|reject>"),
    ("status", 0, "[<package>]"),
    ("set-aside", 0, "[<package>]"),
])
def test_a_wrong_word_count_is_a_usage_error(started, action, words, shape):
    before = (package.dir_for(started, SLUG) / "package.md").read_bytes()
    counts = [words + 2] + ([words - 1] if words else [])
    for count in counts:
        code, out = mw(started, "production", action, *(["w"] * count))
        assert (code, out) == (1, "usage: mw production %s %s (with that command's options)\n" % (action, shape))
    assert (package.dir_for(started, SLUG) / "package.md").read_bytes() == before


def test_production_with_no_action_is_a_usage_error(started):
    code, out = mw(started, "production")
    assert code == 1 and out.startswith("usage: mw production ")


def test_help_defines_step_and_attempt_and_says_what_a_note_may_hold(started):
    assert "production state of an approved package" in " ".join(mw(started, "--help")[1].split())
    code, out = mw(started, "production", "--help")
    assert code == 0
    assert "step: the number issued each time a stage begins; the stage's file must quote it\n" in out
    assert "attempt: how many times a task has gone back to an earlier stage\n" in out
    flat = " ".join(out.split())
    for line in ("start production of an approved package that has a production plan",
                 "accept a stage's file and move to the next stage",
                 "record that a check failed and go back",
                 "record a person's answer to a stage that waits for one",
                 "show each task's stage and the answers recorded",
                 "set a plan aside so the package has no plan; only while it is being shaped, and nothing is "
                 "deleted"):
        assert line in flat
    aside = " ".join(mw(started, "production", "set-aside", "--help")[1].split())
    assert ("move production-plan.md into the package's production-planner folder, so the package has no plan. "
            "Allowed only while the package is being shaped; to do it for an agreed package, amend it first with "
            "mw package amend. Nothing is deleted.") in aside
    answer = " ".join(mw(started, "production", "answer", "--help")[1].split())
    assert ("what the person was asked and what they answered, on one line (up to 500 characters), in your own "
            "words; name Roles or \"the human\", never people; no personal data or secrets") in answer
    assert "comma-separated task ids to redo (final review only)" in answer
    assert "comma-separated task ids to redo (final review only)" in " ".join(
        mw(started, "production", "fail", "--help")[1].split())


def test_an_unknown_package_is_refused_by_every_production_command(started):
    for command in (("start", "ghost"), ("status", "ghost"), ("pass", "ghost", "store", "build")):
        assert refused(started, "production", *command).startswith("no open package named ghost.")


def test_log_lines_hold_no_absolute_path(complete):
    assert str(complete) not in log(complete)
    assert str(complete) not in (package.dir_for(complete, SLUG) / "package.md").read_text()


def test_a_damaged_shipped_format_is_an_error_for_every_command(started, tmp_path, monkeypatch):
    from masterwork import project
    (tmp_path / "standard.yaml").write_text("schema_version: 1\nid: standard\nstages: []\n")
    (tmp_path / "closing.yaml").write_text((project.FORMATS / "closing.yaml").read_text())
    monkeypatch.setattr(project, "FORMATS", tmp_path)
    art(started, "store", "build", 1)
    for command in (("pass", SLUG, "store", "build"), ("status", SLUG)):
        code, out = mw(started, "production", *command)
        assert code == 1 and out.startswith("formats/standard.yaml is not valid: "), out


def test_functions_refuse_with_guard_errors_not_plain_ones(started):
    with pytest.raises(GuardError):
        production.pass_stage(started, SLUG, "store", "build")
    assert not issubclass(MasterworkError, GuardError)
