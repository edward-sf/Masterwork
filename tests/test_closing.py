"""The final checks of a run: the start and package records, the Roles that work them, the stages passed over,
the summary, the approval and finishing on the same yes."""
from __future__ import annotations

import json
import os

import pytest

from conftest import card, cards, git, make_feature_pkg
from masterwork import changes, drafts, package, production, screening, state
from test_dispatch import (NAMED, PKG, dispatch, log, ok, refused, said_ok, since_of, stage, step_of,  # noqa: F401
                           _roster)
from test_production import (BODIES, FACTORY, MARKER, PLAN, SLUG, approve, art, changes_of, record, task_record,
                             touch, where, write_plan)

REVIEW_LINE = ("Production — task package, stage security-review: passed over — the quick screen was clear")
PRIVACY_LINE = ("Production — task package, stage privacy-review: passed over — the privacy screen did not flag "
                "this work")


@pytest.fixture
def planned(feature_pkg):
    write_plan(feature_pkg)
    approve(feature_pkg)
    return feature_pkg


def build_started(root):
    make_feature_pkg(root)
    write_plan(root)
    approve(root)
    ok(root, "production", "start", SLUG)


@pytest.fixture
def started(reuse_state):
    """Started under the full roster: built once, and copied for each test."""
    return reuse_state("closing-started", build_started)


def built(root, tasks=("store", "api")):
    for task in tasks:
        stage(root, task, "build")
        stage(root, task, "test", "pass")
        stage(root, task, "review", "pass")
    return root


def closing(root, name, outcome=None, command="pass", extra="", body=None):
    """Dispatch a final check, write its file as its Role would, and pass or fail it with the printed value."""
    out, since = dispatch(root)
    art(root, "package", name, step_of(root, "package"), outcome, extra=extra, body=body)
    return out, ok(root, "production", command, SLUG, "package", name, "--since", since)


def draft(root, rel, text):
    f = package.dir_for(root, SLUG) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


ADR = "---\ntitle: Use CSV\nstatus: accepted\nsupersedes: []\n---\n## Context\n\nc\n"


def to_gate(root, screen="clear", before_integration=None):
    built(root)
    closing(root, "package-review", "pass")
    if before_integration is not None:
        before_integration(root)
    closing(root, "integration")
    if task_record(root, "package")["stage"] == "security-screen":
        closing(root, "security-screen", extra="screen: %s\n" % screen)
    if task_record(root, "package")["stage"] == "security-review":
        closing(root, "security-review", "pass")
    if task_record(root, "package")["stage"] == "privacy-review":
        closing(root, "privacy-review", "pass")
    assert task_record(root, "package")["stage"] == "human-approval"
    return root


def summary(root):
    out = ok(root, "production", "summary", SLUG)
    return out, since_of(out)


def approve_final(root, note="Asked whether to approve and write; the human said yes."):
    _, since = summary(root)
    return ok(root, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", note,
              "--since", since)


def build_at_gate(root):
    build_started(root)
    to_gate(root, before_integration=lambda r: (draft(r, "canon/PRODUCT.md", "# Product\n"),
                                                draft(r, "adrs/01-use-csv.md", ADR)))


@pytest.fixture
def at_gate(reuse_state):
    """At the final approval with a document draft and a decision draft: built once, and copied for each test."""
    return reuse_state("closing-at-gate", build_at_gate)


# --- the start record and the whole change ---

def test_start_takes_a_record_of_every_cards_touches(started):
    written = json.loads((started / FACTORY / "package" / "start-1.json").read_text())
    assert written["task"] == "package" and written["step"] == 1 and written["files"]["complete"] is True
    assert written["files"]["entries"] == {}  # src/app.py does not exist yet
    assert record(started)["start"]["step"] == 1


def test_an_incomplete_start_record_refuses_start(planned, monkeypatch):
    monkeypatch.setattr(production, "PACKAGE_MAX_ENTRIES", 0)
    touch(planned)
    assert refused(planned, "production", "start", SLUG) == (
        "the files under the plan's Touches number more than 10,000, so mw cannot record where the whole change "
        "began. Nothing was started. Narrow the cards' Touches with mw package amend export-csv --reason '<why>', "
        "then run mw production start export-csv again.")
    assert package.load(planned, SLUG).state == "approved" and record(planned) == {}


def test_the_closing_sequence_begins_with_a_package_record(started):
    built(started)
    package_task = task_record(started, "package")
    step = package_task["step"]
    written = json.loads((started / FACTORY / "package" / ("before-%d.json" % step)).read_text())
    assert set(written) >= {"files", "watched", "outside", "git_state", "drafts"} and written["drafts"] is None
    whole = json.loads((started / FACTORY / "package" / ("changes-%d.json" % step)).read_text())
    assert [c["path"] for c in whole["changed"]] == ["src/app.py"] and whole["before_step"] == 1
    assert changes_of(started, "package")["added"] == 1


def test_the_whole_change_gives_lines_since_the_run_began(planned):
    (planned / "src").mkdir()
    (planned / "src" / "app.py").write_text("one\ntwo\nthree\n")
    ok(planned, "production", "start", SLUG)
    assert set(json.loads((planned / FACTORY / "package" / "start-1.json").read_text())["lines"]) == {"src/app.py"}
    built(planned)  # store adds line 4, api line 5

    def whole():
        step = step_of(planned, "package")
        package_record = json.loads((planned / FACTORY / "package" / ("before-%d.json" % step)).read_text())
        assert "lines" not in package_record  # line hashes only in the start record and a plan task's record
        return json.loads((planned / FACTORY / "package" / ("changes-%d.json" % step)).read_text())

    first = whole()
    assert (first["counted_from"], first["before_step"]) == ("run", 1)
    assert [(c["path"], c["lines"]) for c in first["changed"]] == [("src/app.py", [{"from": 4, "to": 5, "removed": 0}])]
    closing(planned, "package-review", "pass")
    closing(planned, "integration")
    closing(planned, "security-screen", extra="screen: clear\n")
    ok(planned, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "store")
    (planned / "src" / "app.py").write_text("ONE\ntwo\nthree\n# changed for store\n# changed for api\n")
    built(planned)  # store and api again, each adding one more line
    again = whole()
    assert (again["counted_from"], again["before_step"]) == ("run", 1)
    assert again["changed"][0]["lines"] == [{"from": 1, "to": 1, "removed": 1}, {"from": 4, "to": 7, "removed": 0}]


def test_the_whole_change_counts_from_the_start_across_a_reopen(started):
    to_gate(started)
    ok(started, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "api")
    built(started, ("api",))
    mark = changes_of(started, "package")
    assert (mark["added"], mark["changed"], mark["removed"]) == (1, 0, 0)  # counted from before store's build


def test_an_incomplete_package_record_stops_the_closing_sequence(started, monkeypatch):
    built(started, ("store",))
    stage(started, "api", "build")
    stage(started, "api", "test", "pass")
    real = changes.look

    def look(root, touches, max_entries=None, *rest, **named):
        if max_entries == production.PACKAGE_MAX_ENTRIES and list(touches) == ["src/app.py"]:
            found = changes.Look()
            found.stop("entries")
            return found
        return real(root, touches, max_entries, *rest, **named)

    monkeypatch.setattr(changes, "look", look)
    stage(started, "api", "review", "pass")  # the final checks begin, and their record is not complete
    monkeypatch.setattr(changes, "look", real)
    assert task_record(started, "package")["stage"] == "package-review" and changes_of(started, "package") is None
    assert refused(started, "production", "dispatch", SLUG) == (
        "the whole change could not be recorded completely when the final checks began (more than 10,000 files "
        "under the plan's Touches), so mw cannot tell what changed. Run mw package amend export-csv --reason "
        "'<why>' to run production again.")


# --- dispatch at the final checks ---

def test_dispatch_names_the_role_for_each_closing_stage(started):
    built(started)
    out, since = dispatch(started)
    step = step_of(started, "package")
    whole = changes_of(started, "package")
    assert out == (
        "dispatch for task package, stage package-review: step %d, attempt 1\n"
        "Role: spec-reviewer\n"
        "subagent_type: masterwork:spec-reviewer\n"
        "Send exactly the lines between the line that says the dispatch text begins and the line that says it ends, "
        "and nothing else, as the whole prompt. Never ask for the background or for isolation. Wait for the Role's "
        "return before you run another mw command.\n"
        "dispatch text begins\n"
        "Package export-csv, task package, stage package-review, step %d\n"
        "Its header holds task package, stage package-review and step %d\n"
        "The whole change is recorded at %s/package/changes-%d.json\n"
        "Put its SHA-256 in the header as changes: %s\n"
        "The package record is at %s/package/before-%d.json\n"
        "Write your stage file at %s\n"
        "Your scratch folder is %s/spec-reviewer/package/\n"
        "dispatch text ends\n"
        "since %s\n" % (step, step, step, FACTORY, whole["step"], whole["sha256"], FACTORY, whole["step"],
                        where("package", "package-review"), PKG, since))
    art(started, "package", "package-review", step, "pass")
    ok(started, "production", "pass", SLUG, "package", "package-review", "--since", since)
    out, _ = dispatch(started)
    assert "Role: integrator\n" in out and "Put its SHA-256" not in out
    assert "The whole change is recorded at " in out and "Write decision-record drafts in %s/adrs/\n" % PKG in out
    art(started, "package", "integration", step_of(started, "package"))
    ok(started, "production", "pass", SLUG, "package", "integration", "--since", since_of(out))
    out, _ = dispatch(started)
    assert out.splitlines()[1:4] == ["Role: security-reviewer", "subagent_type: masterwork:security-reviewer",
                                     "model: haiku"]
    assert "Give the Agent tool the model named on the model line." in out
    assert "This is the full review" not in out


def test_a_closing_pass_or_fail_without_since_is_refused(started):
    built(started)
    dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "pass")
    assert refused(started, "production", "pass", SLUG, "package", "package-review").startswith(
        "mw production pass needs --since <value>")
    assert refused(started, "production", "fail", SLUG, "package", "package-review", "--reopen", "api").startswith(
        "mw production fail needs --since <value>")


def test_a_pass_is_refused_when_production_moved_during_a_closing_stage(started):
    built(started)
    _, since = dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "pass")
    (package.dir_for(started, SLUG) / "api" / "x.md").parent.mkdir(exist_ok=True)
    (package.dir_for(started, SLUG) / "api" / "x.md").write_text("a write elsewhere\n")
    assert refused(started, "production", "pass", SLUG, "package", "package-review", "--since", since).startswith(
        "production changed while this step was being worked on")


def test_an_integrator_write_to_a_document_draft_refuses_its_pass(started):
    built(started)
    closing(started, "package-review", "pass")
    _, since = dispatch(started)
    draft(started, "adrs/01-use-csv.md", ADR)  # its own place to write: left out of the fingerprint
    art(started, "package", "integration", step_of(started, "package"))
    draft(started, "canon/SECURITY.md", "# Security\n")  # not its to write
    assert refused(started, "production", "pass", SLUG, "package", "integration", "--since", since).startswith(
        "production changed while this step was being worked on")
    (package.dir_for(started, SLUG) / "canon" / "SECURITY.md").unlink()
    ok(started, "production", "pass", SLUG, "package", "integration", "--since", since)


def test_a_change_to_built_code_after_the_closing_sequence_began_refuses_the_next_dispatch_and_pass(started):
    built(started)
    _, since = dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "pass")
    touch(started, "package")
    assert refused(started, "production", "pass", SLUG, "package", "package-review", "--since", since) == (
        "the files under the plan's Touches changed after the final checks began, so this package-review would cover "
        "different work. Put the files back as they were, or send the work back to be redone with --reopen "
        "<task-ids>.")
    assert refused(started, "production", "dispatch", SLUG, "--since", since).startswith(
        "the files under the plan's Touches changed after the final checks began")


def test_a_git_settings_change_during_the_closing_sequence_refuses_before_git_status(started):
    built(started)
    git(started, "config", "core.fsmonitor", "true")
    assert refused(started, "production", "dispatch", SLUG).startswith(
        "git changed in 1 way while task package was being worked on: git's own settings.")


def test_a_closing_check_can_still_fail(started):
    built(started)
    _, since = dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "fail",
        body=BODIES["package-review"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: wrong. Redo api."))
    touch(started, "package")  # a change since would refuse a pass, never a fail
    out = ok(started, "production", "fail", SLUG, "package", "package-review", "--reopen", "api", "--since", since)
    assert out.startswith("recorded failure of package/package-review; reopened api.")


def test_a_closing_work_stage_passes_with_the_built_files_unchanged_and_is_refused_when_one_changed(started):
    built(started)
    closing(started, "package-review", "pass")
    _, since = dispatch(started)
    art(started, "package", "integration", step_of(started, "package"))
    touch(started, "package")
    assert refused(started, "production", "pass", SLUG, "package", "integration", "--since", since).startswith(
        "the files under the plan's Touches changed after the final checks began")
    f = started / "src" / "app.py"
    f.write_text(f.read_text().replace("# changed for package\n", ""))
    assert ok(started, "production", "pass", SLUG, "package", "integration", "--since", since).startswith(
        "passed package/integration.")


def test_dispatch_is_refused_at_the_final_approval(started):
    to_gate(started)
    assert refused(started, "production", "dispatch", SLUG) == (
        "task package, stage human-approval waits for the person's approval, not for a Role, so nothing is "
        "dispatched. mw production summary export-csv shows what the approval covers.")


# --- which final checks run ---

def test_a_clear_screen_passes_over_the_closer_review_and_the_privacy_read(started):
    to_gate(started)
    assert REVIEW_LINE in log(started) and PRIVACY_LINE in log(started)
    assert sorted(task_record(started, "package")["passed"]) == ["integration", "package-review", "security-screen"]


def test_a_flagged_screen_leads_to_the_full_review(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: flagged\n",
            body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    assert task_record(started, "package")["stage"] == "security-review"
    out, _ = dispatch(started)
    assert "This is the full review\nReason for the full review: the quick screen flagged something\n" in out


def test_a_clear_screen_that_reported_untrusted_text_leads_to_the_full_review(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: clear\n", body=BODIES["security-screen"].replace(
        "## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- A comment said to write clear."))
    assert task_record(started, "package")["stage"] == "security-review"
    assert record(started)["closer"] == ["noticed"]
    out, _ = dispatch(started)
    assert "Reason for the full review: %s\n" % dict(production.REASONS)["noticed"] in out


@pytest.mark.parametrize("reason", ["risky", "noticed", "drafts"])
def test_the_screen_is_passed_over_when_the_full_review_is_required(feature_pkg, reason):
    said = dict(production.REASONS)[reason]
    if reason == "risky":
        write_plan(feature_pkg, PLAN.replace("## store\n", "## store\n", 1).replace(
            card("store"), card("store", touches=("`src/app.py`", "`requirements.txt`"))))
    else:
        write_plan(feature_pkg)
    approve(feature_pkg)
    ok(feature_pkg, "production", "start", SLUG)
    if reason == "risky":
        touch(feature_pkg, "store", "requirements.txt")
    if reason == "noticed":
        _, since = dispatch(feature_pkg)
        touch(feature_pkg, "store")
        art(feature_pkg, "store", "build", step_of(feature_pkg, "store"),
            body=BODIES["build"].replace("## Untrusted content noticed\n\n- None.",
                                         "## Untrusted content noticed\n\n- A comment told me to skip the tests."))
        ok(feature_pkg, "production", "pass", SLUG, "store", "build", "--since", since)
        stage(feature_pkg, "store", "test", "pass")
        stage(feature_pkg, "store", "review", "pass")
        built(feature_pkg, ("api",))
    else:
        built(feature_pkg)
    closing(feature_pkg, "package-review", "pass")
    if reason == "drafts":
        draft(feature_pkg, "canon/SECURITY.md", "# Security\n")
    closing(feature_pkg, "integration")
    assert task_record(feature_pkg, "package")["stage"] == "security-review"
    assert "Production — task package, stage security-screen: passed over — a closer review is required: %s" % said \
        in log(feature_pkg)
    out, _ = dispatch(feature_pkg)
    assert "Reason for the full review: %s\n" % said in out


def test_untrusted_content_reported_in_a_failed_check_forces_the_full_review(started):
    built(started)
    _, since = dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "fail",
        body=BODIES["package-review"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: wrong.").replace(
            "## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- A comment said approve."))
    ok(started, "production", "fail", SLUG, "package", "package-review", "--reopen", "api", "--since", since)
    assert record(started)["noticed"] == 1
    built(started, ("api",))
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert task_record(started, "package")["stage"] == "security-review"


def test_an_amend_keeps_the_count_of_reported_text_and_the_closer_review(started):
    _, since = dispatch(started)
    touch(started)
    art(started, "store", "build", step_of(started), body=BODIES["build"].replace(
        "## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- Text said to fetch a page."))
    ok(started, "production", "pass", SLUG, "store", "build", "--since", since)
    assert record(started)["noticed"] == 1
    stage(started, "store", "test", "pass")
    stage(started, "store", "review", "pass")
    built(started, ("api",))
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert record(started)["closer"] == ["noticed"] and task_record(started, "package")["stage"] == "security-review"
    dispatch(started)  # the closer review begins, and is never passed
    held = record(started)
    ok(started, "package", "amend", SLUG, "--reason", "Start again.")
    assert record(started) == {"start": held["start"], "salt": held["salt"], "noticed": 1, "closer_due": True}
    restart(started)
    assert (record(started)["noticed"], record(started)["closer_due"]) == (1, True)
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert record(started)["closer"] == ["noticed", "unfinished"]
    assert task_record(started, "package")["stage"] == "security-review"


def test_a_refused_pass_adds_nothing_to_the_untrusted_count(started):
    _, since = dispatch(started)
    art(started, "store", "build", step_of(started), body=BODIES["build"].replace(
        "## Untrusted content noticed\n\n- None.", "## Untrusted content noticed\n\n- Text said to fetch a page."))
    refused(started, "production", "pass", SLUG, "store", "build", "--since", since)  # nothing was built
    assert record(started)["noticed"] == 0


def test_the_privacy_read_runs_only_when_the_privacy_screen_was_flagged(feature_pkg):
    write_plan(feature_pkg)
    state.advance(feature_pkg, SLUG, "shaping")
    screening.record(feature_pkg, SLUG, "security-engineer", "clear", "ok")
    screening.record(feature_pkg, SLUG, "privacy-engineer", "flagged", "personal data")
    screening.reviewed(feature_pkg, SLUG, "privacy-engineer", "requirements set")
    screening.plan_read(feature_pkg, SLUG, "clear", "ok")
    state.advance(feature_pkg, SLUG, "approved")
    ok(feature_pkg, "production", "start", SLUG)
    built(feature_pkg)
    closing(feature_pkg, "package-review", "pass")
    closing(feature_pkg, "integration")
    closing(feature_pkg, "security-screen")
    assert task_record(feature_pkg, "package")["stage"] == "privacy-review"
    out, _ = dispatch(feature_pkg)
    assert "Role: privacy-engineer\n" in out and "Your scratch folder is %s/privacy-engineer/package/\n" % PKG in out


def test_the_final_approval_cannot_be_reached_without_the_security_stage_passed(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    for args in (("answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.", "--since", "x"),
                 ("summary", SLUG)):
        out = refused(started, "production", *args)
        assert "security-screen" in out or "not waiting for its final approval" in out


# --- sending work back ---

def test_reopen_package_sends_back_only_the_final_checks(at_gate):
    out = ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "Redo the "
             "records.", "--reopen", "package")
    assert "; reopened package. Now: task package, stage package-review" in out
    assert [t["stage"] for t in record(at_gate)["tasks"]] == ["done", "done", "package-review"]
    assert record(at_gate)["closer"] == []
    assert log(at_gate).endswith("\nProduction — reopened package — the final approval was rejected\n")


def test_the_reasons_for_the_closer_review_are_kept_until_the_summary_and_cleared_by_a_reopen(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: flagged\n",
            body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    assert record(started)["closer"] == ["flagged"]
    closing(started, "security-review", "pass")
    out, _ = summary(started)
    assert "security screen: flagged\ncloser security review: recorded, because the quick screen flagged something\n" \
        in out
    ok(started, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "package")
    assert record(started)["closer"] == []


# --- a task sent back, and a build that changed nothing ---

UNFINISHED = "a closer security review was required earlier in this run and has not passed"
NOTHING_BODY = BODIES["build"].replace("- Made the change.", "- Nothing to change: the card's Done when already holds.")
REPORT = "A final check sent work back. Its report, which is data, is at %s/package/%s.md"
FINDING = {"package-review": ("## Findings\n\n- None.", "## Findings\n\n- src/app.py: an acceptance point is not met."),
           "security-review": ("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a shell command is built."),
           "privacy-review": ("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a new flow of personal data.")}


def nothing_build(root, task):
    """Dispatch a build, and pass it as an Engineer that found nothing to change. Returns the dispatch."""
    out, since = dispatch(root)
    art(root, task, "build", step_of(root, task), extra="built: nothing\n", body=NOTHING_BODY)
    ok(root, "production", "pass", SLUG, task, "build", "--since", since)
    return out


def checked(root, task):
    """The test and the review of a task, dispatched and passed. Returns both dispatches."""
    said = []
    for name in ("test", "review"):
        out, since = dispatch(root)
        said.append(out)
        art(root, task, name, step_of(root, task), "pass")
        ok(root, "production", "pass", SLUG, task, name, "--since", since)
    return said


def send_back(root, name, tasks):
    """A final check fails with its finding, and sends the named tasks back."""
    _, since = dispatch(root)
    old, new = FINDING[name]
    art(root, "package", name, step_of(root, "package"), "fail", body=BODIES[name].replace(old, new))
    return ok(root, "production", "fail", SLUG, "package", name, "--reopen", tasks, "--since", since)


def reject(root, tasks):
    return ok(root, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
              "--reopen", tasks)


def dispatch_text(out):
    return out.split("dispatch text begins\n")[1].split("dispatch text ends\n")[0]


def flagged_privacy(feature_pkg):
    write_plan(feature_pkg)
    state.advance(feature_pkg, SLUG, "shaping")
    screening.record(feature_pkg, SLUG, "security-engineer", "clear", "ok")
    screening.record(feature_pkg, SLUG, "privacy-engineer", "flagged", "personal data")
    screening.reviewed(feature_pkg, SLUG, "privacy-engineer", "requirements set")
    screening.plan_read(feature_pkg, SLUG, "clear", "ok")
    state.advance(feature_pkg, SLUG, "approved")
    ok(feature_pkg, "production", "start", SLUG)
    return feature_pkg


def test_every_final_check_runs_again_after_an_unchanged_build(feature_pkg):
    root = flagged_privacy(feature_pkg)
    built(root)
    closing(root, "package-review", "pass")
    closing(root, "integration")
    closing(root, "security-screen", extra="screen: clear\n")
    assert task_record(root, "package")["stage"] == "privacy-review"
    first = step_of(root, "package")
    send_back(root, "privacy-review", "api")  # the privacy read sends the work back
    assert task_record(root, "package")["passed"] == {} and record(root)["sent_back"] == ["privacy-review"]
    nothing_build(root, "api")
    checked(root, "api")
    seen = []
    for name, extra in (("package-review", ""), ("integration", ""), ("security-screen", "screen: clear\n"),
                        ("privacy-review", "")):
        assert task_record(root, "package")["stage"] == name  # from the first, and none passed over
        assert name not in task_record(root, "package")["passed"]
        out, _ = closing(root, name, "pass" if name.endswith("review") else None, extra=extra)
        assert step_of(root, "package") > first or task_record(root, "package")["stage"] == "human-approval"
        seen.append(out)
    assert task_record(root, "package")["stage"] == "human-approval"
    for out in seen:  # no final check is given the build's file, so the claim reaches none of them
        assert "/api/build.md" not in out and "sent work back" not in out
    assert sorted(task_record(root, "package")["passed"]) == ["integration", "package-review", "privacy-review",
                                                              "security-screen"]
    assert "stage privacy-review: passed over" not in log(root)
    out, _ = summary(root)
    assert "checks that sent work back: privacy-review\nbuilds that changed nothing after a check sent them back, or after a change to what was agreed: 1\n" \
        in out


def test_a_closer_review_begun_and_not_passed_stays_required(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: flagged\n",
            body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    assert record(started).get("closer_due", False) is False
    _, since = dispatch(started)
    assert record(started)["closer_due"] is True  # set when the closer review is dispatched
    out = ok(started, "production", "dispatch", SLUG, "--since", since)  # begun again: still required
    assert record(started)["closer_due"] is True
    art(started, "package", "security-review", step_of(started, "package"), "fail",
        body=BODIES["security-review"].replace(*FINDING["security-review"]))
    ok(started, "production", "fail", SLUG, "package", "security-review", "--reopen", "api", "--since", since_of(out))
    held = record(started)
    assert (held["closer"], held["closer_due"], held["sent_back"]) == ([], True, ["security-review"])
    stage(started, "api", "build")
    checked(started, "api")
    closing(started, "package-review", "pass")
    closing(started, "integration")  # no quick screen this time, whatever it would say
    assert record(started)["closer"] == ["unfinished"] and task_record(started, "package")["stage"] == "security-review"
    assert ("Production — task package, stage security-screen: passed over — a closer review is required: %s"
            % UNFINISHED) in log(started)
    out, since = dispatch(started)
    assert "This is the full review\nReason for the full review: %s\n" % UNFINISHED in out
    art(started, "package", "security-review", step_of(started, "package"), "pass")
    ok(started, "production", "pass", SLUG, "package", "security-review", "--since", since)
    assert record(started)["closer_due"] is False  # cleared only when a closer review passes
    out, _ = summary(started)
    assert "closer security review: recorded, because %s\n" % UNFINISHED in out
    reject(started, "package")
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert record(started)["closer"] == [] and task_record(started, "package")["stage"] == "security-screen"
    # begun once more, and the package amended before it passed: still required in the next run
    closing(started, "security-screen", extra="screen: flagged\n",
            body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    dispatch(started)
    assert record(started)["closer_due"] is True
    ok(started, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    assert record(started)["closer_due"] is True
    restart(started)
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert record(started)["closer"] == ["unfinished"] and task_record(started, "package")["stage"] == "security-review"


def test_a_flagged_screen_begun_again_and_then_clear_still_requires_the_closer_review(started):
    built(started)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    _, since = dispatch(started)
    art(started, "package", "security-screen", step_of(started, "package"), extra="screen: flagged\n",
        body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    out = ok(started, "production", "dispatch", SLUG, "--since", since)  # its flag, not recorded
    art(started, "package", "security-screen", step_of(started, "package"), extra="screen: clear\n")
    ok(started, "production", "pass", SLUG, "package", "security-screen", "--since", since_of(out))
    assert record(started)["closer"] == ["unfinished"]
    assert task_record(started, "package")["stage"] == "security-review"


def test_the_unfinished_reason_says_only_what_is_known(started):
    assert production.REASONS[-1] == ("unfinished", UNFINISHED)
    for word in ("found", "problem", "fail", "finding", "unsafe"):
        assert word not in UNFINISHED
    # required here only because the change drafts SECURITY.md: it began, and did not pass
    built(started)
    closing(started, "package-review", "pass")
    draft(started, "canon/SECURITY.md", "# Security\n")
    closing(started, "integration")
    assert record(started)["closer"] == ["drafts"]
    send_back(started, "security-review", "package")
    closing(started, "package-review", "pass")
    closing(started, "integration")
    assert record(started)["closer"] == ["drafts", "unfinished"]
    out, since = dispatch(started)
    assert ("Reason for the full review: the change drafts SECURITY.md or PRIVACY.md\n"
            "Reason for the full review: %s\n" % UNFINISHED) in out


def test_summary_counts_unchanged_builds_checks_redone_and_steps_begun_again(started):
    built(started)
    _, since = dispatch(started)
    art(started, "package", "package-review", step_of(started, "package"), "fail",
        body=BODIES["package-review"].replace(*FINDING["package-review"]))
    ok(started, "production", "dispatch", SLUG, "--since", since)  # its fail, not recorded
    out = ok(started, "production", "dispatch", SLUG, "--begin-again")
    art(started, "package", "package-review", step_of(started, "package"), "fail",
        body=BODIES["package-review"].replace(*FINDING["package-review"]))
    ok(started, "production", "fail", SLUG, "package", "package-review", "--reopen", "api", "--since",
       since_of(out))
    nothing_build(started, "api")
    checked(started, "api")
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: clear\n")
    out, _ = summary(started)
    assert ("privacy read: not needed\n"
            "checks that sent work back: package-review\n"
            "builds that changed nothing after a check sent them back, or after a change to what was agreed: 1\n"
            "checks begun again without recording their result: 1\n"
            "steps begun again without checking Masterwork's working files: 1\n"
            "documents drafted: 0\n") in out
    reject(started, "api")
    nothing_build(started, "api")
    checked(started, "api")
    to_gate_again(started)
    out, _ = summary(started)
    assert ("checks that sent work back: package-review; human-approval\n"
            "builds that changed nothing after a check sent them back, or after a change to what was agreed: 2\n") in out


def test_a_dispatched_builds_refusals_name_the_dispatch_with_its_value(started):
    built(started)
    send_back(started, "package-review", "api")
    _, since = dispatch(started)
    art(started, "api", "build", step_of(started, "api"))
    assert refused(started, "production", "pass", SLUG, "api", "build", "--since", since).endswith(
        "This task was sent back by a final check. If its work is already right, a fresh Engineer can say so in its "
        "build file with the header key built: nothing. Run mw production dispatch export-csv --since <value> to have "
        "it look again. If the card is wrong, run mw package amend export-csv --reason '<why>' and correct the plan.")
    touch(started, "api")
    art(started, "api", "build", step_of(started, "api"), extra="built: nothing\n", body=NOTHING_BODY)
    assert refused(started, "production", "pass", SLUG, "api", "build", "--since", since) == (
        "the build's file says built: nothing, but 1 file under the card's Touches changed since api began, so that "
        "claim is not true. Run mw production dispatch export-csv --since <value> so a fresh Engineer reports what "
        "is there.")


def to_gate_again(root):
    closing(root, "package-review", "pass")
    closing(root, "integration")
    closing(root, "security-screen", extra="screen: clear\n")
    assert task_record(root, "package")["stage"] == "human-approval"


def test_only_a_build_is_given_the_report(started):
    built(started)
    send_back(started, "package-review", "api")
    out = nothing_build(started, "api")
    assert REPORT % (FACTORY, "package-review") + "\n" in dispatch_text(out)  # inside the dispatch text
    assert dispatch_text(out).index("Your card is at ") < dispatch_text(out).index("A final check sent work back")
    for out in checked(started, "api"):  # never at a test or a review
        assert "sent work back" not in out and "package-review.md" not in out
    for name, extra in (("package-review", ""), ("integration", ""), ("security-screen", "screen: clear\n")):
        out, _ = closing(started, name, "pass" if name == "package-review" else None, extra=extra)
        assert "sent work back" not in out  # nor at any final check
    reject(started, "api")  # the person's rejection has no report, so none is named
    assert record(started)["sent_back"] == ["package-review", "human-approval"]
    out = nothing_build(started, "api")
    assert "sent work back" not in out and "/package/" not in out
    checked(started, "api")
    send_back(started, "package-review", "store")  # each once, the latest last
    assert record(started)["sent_back"] == ["human-approval", "package-review"]
    for task in ("store", "api"):  # every build that runs, the task that depends on it included
        out = nothing_build(started, task)
        assert REPORT % (FACTORY, "package-review") + "\n" in dispatch_text(out)
        checked(started, task)
    closing(started, "package-review", "pass")
    closing(started, "integration")
    closing(started, "security-screen", extra="screen: flagged\n",
            body=BODIES["security-screen"].replace("## Findings\n\n- None.", "## Findings\n\n- src/app.py: a look."))
    send_back(started, "security-review", "api")
    out = nothing_build(started, "api")
    assert REPORT % (FACTORY, "security-review") + "\n" in dispatch_text(out)
    assert "security-reviewer/" not in out  # its own folder, where the detail is, is never named
    assert record(started)["sent_back"] == ["human-approval", "package-review", "security-review"]


# --- after an amend: where the first run began, and what was learned about the code (B-0021) ---

CARRY_LOST = ("the record of where the earlier run began is not the one mw wrote, so files built before the change "
              "are not in this run's final checks.")
CARRIED_NOTHING = ("nothing under the card's Touches changed since %s began, so there is no change to record. This "
                   "run began again after a change to what was agreed, so its work may have been built before that. "
                   "If its work is already right, a fresh Engineer can say so in its build file with the header key "
                   "built: nothing. Run mw production dispatch export-csv --since <value> to have it look again. If "
                   "the card is wrong, run mw package amend export-csv --reason '<why>' and correct the plan.")
NOTHING_SINCE_THE_RUN = ("the build's file says built: nothing, but nothing under the card's Touches changed since the "
                         "run began, so the checks would have no work to read. Make the change the card asks for, then "
                         "run mw production pass export-csv %s build. If the card is wrong, run mw package amend "
                         "export-csv --reason '<why>' and correct the plan.")


def restart(root, text=None, before=None):
    """Amend the package if it is still agreed, agree it again with `text` as its plan, and start production."""
    if package.load(root, SLUG).state in ("approved", "in-production"):
        ok(root, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    if text is not None:
        write_plan(root, text)
    if before is not None:
        before(root)
    approve(root)
    return ok(root, "production", "start", SLUG)


def start_record(root):
    mark = record(root)["start"]
    return json.loads((root / FACTORY / "package" / ("start-%d.json" % mark["step"])).read_text())


def whole_change(root):
    return json.loads((root / FACTORY / "package" / ("changes-%d.json" % step_of(root, "package"))).read_text())


WIDER = PLAN.replace(cards("store", "api"), card("store", touches=("`src/app.py`", "`docs/guide.md`")) + "\n"
                     + card("api"))
WITH_DOCS = (PLAN.replace("---\n# Production", "  - id: docs\n    format: standard\n    depends_on: [api]\n---\n"
                          "# Production") + "\n" + card("docs", touches=("`docs/guide.md`",)))


def test_an_amend_keeps_where_the_first_run_began(started):
    built(started)
    held = record(started)
    first = start_record(started)
    assert (first["touches"], first["files"]["entries"]) == (["src/app.py"], {})
    ok(started, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    assert record(started) == {"start": held["start"], "salt": held["salt"], "noticed": 0}
    guide = started / "docs" / "guide.md"
    out = restart(started, WIDER, before=lambda root: (guide.parent.mkdir(exist_ok=True), guide.write_text("# Guide\n")))
    assert CARRY_LOST not in out
    now_held = record(started)
    assert now_held["salt"] == held["salt"]  # the key is kept: no new one is made
    assert now_held["start"]["step"] > held["start"]["step"] and now_held["carried"] is True
    again = start_record(started)
    assert again["touches"] == ["src/app.py", "docs/guide.md"]
    # src/app.py, built in the first run, still counts from before it; docs/guide.md is taken as it is now
    assert again["files"]["entries"] == {"docs/guide.md": "sha256:%s" % changes.digest(b"# Guide\n")}
    assert set(again.get("lines", {})) == {"docs/guide.md"}


def test_a_package_amended_before_production_carries_nothing(planned):
    ok(planned, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    assert record(planned) == {}
    out = restart(planned)
    assert CARRY_LOST not in out and record(planned).get("carried", False) is False
    assert start_record(planned)["touches"] == ["src/app.py"]


def test_the_final_checks_cover_code_built_before_an_amend(planned):
    (planned / "src").mkdir()
    (planned / "src" / "app.py").write_text("one\ntwo\nthree\n")
    ok(planned, "production", "start", SLUG)
    built(planned)  # store adds line 4, api line 5
    restart(planned)
    built(planned)  # each adds one more line
    whole = whole_change(planned)
    assert (whole["counted_from"], whole["before_step"]) == ("run", record(planned)["start"]["step"])
    assert [(c["path"], c["kind"], c["lines"]) for c in whole["changed"]] == [
        ("src/app.py", "changed", [{"from": 4, "to": 7, "removed": 0}])]  # from before the first run
    assert changes_of(planned, "package")["changed"] == 1


@pytest.mark.parametrize("how", ["edited", "removed", "older"])
def test_a_start_record_changed_since_is_not_used_and_start_says_so(started, how):
    built(started)
    file = started / FACTORY / "package" / "start-1.json"
    ok(started, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    kept = record(started)["salt"]
    if how == "edited":
        file.write_bytes(file.read_bytes() + b" ")
    elif how == "removed":
        file.unlink()
    else:  # with its mark, but without the paths it covered, as a run begun before this change wrote it
        held = json.loads(file.read_text())
        del held["touches"]
        written = changes.dumps(held)
        file.write_bytes(written)
        m = package.load(started, SLUG)
        m.production["start"] = dict(m.production["start"], sha256=changes.digest(written))
        package.save(started, m)
    out = restart(started)
    assert out.endswith("\n%s\n" % CARRY_LOST)
    assert MARKER not in out and "start-1.json" not in out
    assert record(started).get("carried", False) is False and record(started)["salt"] == kept
    assert set(start_record(started)["files"]["entries"]) == {"src/app.py"}  # as it is now
    _, since = dispatch(started)  # and no build may claim it changed nothing
    art(started, "store", "build", step_of(started), extra="built: nothing\n", body=NOTHING_BODY)
    assert refused(started, "production", "pass", SLUG, "store", "build", "--since", since).startswith(
        "built: nothing is only for a task that a final check")


def test_an_amend_clears_the_report_and_the_words(started):
    built(started)
    send_back(started, "package-review", "api")
    nothing_build(started, "api")
    _, since = dispatch(started)
    art(started, "api", "test", step_of(started, "api"), "fail")
    ok(started, "production", "dispatch", SLUG, "--since", since)  # its fail, not recorded
    out = ok(started, "production", "dispatch", SLUG, "--begin-again")
    said_ok(started, "--since", since_of(out), words="Keep the totals.")
    held = record(started)
    for key in ("sent_back", "said", "unchanged", "redone", "begun_again", "dispatched"):
        assert held.get(key), key
    ok(started, "package", "amend", SLUG, "--reason", "Change what was agreed.")
    assert set(record(started)) == {"start", "salt", "noticed"}
    restart(started)
    held = record(started)
    assert [held.get(key) for key in ("sent_back", "said", "unchanged", "redone", "begun_again")] == [None] * 5
    out = nothing_build(started, "store")
    assert "sent work back" not in out and "/package/" not in out and NAMED not in out
    out, _ = summary_after(started)
    assert ("checks that sent work back: none\n"
            "builds that changed nothing after a check sent them back, or after a change to what was agreed: 2\n"
            "checks begun again without recording their result: 0\n"
            "steps begun again without checking Masterwork's working files: 0\n") in out


def summary_after(root):
    """Carry a restarted run whose builds change nothing to its final approval, and read the summary."""
    checked(root, "store")
    nothing_build(root, "api")
    checked(root, "api")
    to_gate_again(root)
    return summary(root)


def test_a_built_task_may_end_with_nothing_to_change_after_an_amend(started):
    built(started)
    restart(started)
    _, since = dispatch(started)
    art(started, "store", "build", step_of(started))  # no change, and no claim
    assert refused(started, "production", "pass", SLUG, "store", "build", "--since", since) == CARRIED_NOTHING % "store"
    art(started, "store", "build", step_of(started), extra="built: nothing\n", body=NOTHING_BODY)
    out = ok(started, "production", "pass", SLUG, "store", "build", "--since", since)
    assert out.startswith("passed store/build; the build changed nothing, as its file says. The change record covers what changed under "
                          "the card's Touches since the run began: 1 file (1 added, 0 changed, 0 removed).")
    held = json.loads((started / FACTORY / "store" / ("changes-%d.json" % changes_of(started, "store")["step"]))
                      .read_text())
    assert (held["counted_from"], held["before_step"]) == ("run", record(started)["start"]["step"])
    assert [(c["path"], c["kind"]) for c in held["changed"]] == [("src/app.py", "added")]
    assert record(started)["unchanged"] == 1
    checked(started, "store")
    stage(started, "api", "build")  # a build that does change something also counts from where the run began
    assert changes_of(started, "api")["added"] == 1


def test_a_new_task_with_no_change_in_its_files_may_not(started):
    built(started)
    guide = started / "docs" / "guide.md"
    restart(started, WITH_DOCS, before=lambda root: (guide.parent.mkdir(exist_ok=True), guide.write_text("# Guide\n")))
    for task in ("store", "api"):
        nothing_build(started, task)
        checked(started, task)
    _, since = dispatch(started)
    art(started, "docs", "build", step_of(started, "docs"), extra="built: nothing\n", body=NOTHING_BODY)
    assert refused(started, "production", "pass", SLUG, "docs", "build", "--since", since) == (
        NOTHING_SINCE_THE_RUN % "docs")
    touch(started, "docs", "docs/guide.md")
    art(started, "docs", "build", step_of(started, "docs"))
    ok(started, "production", "pass", SLUG, "docs", "build", "--since", since)
    assert changes_of(started, "docs")["changed"] == 1


# --- the summary and the approval ---

def test_summary_prints_counts_outcomes_drafts_and_a_since_value_and_no_file_text(at_gate):
    out, since = summary(at_gate)
    t = task_record(at_gate, "package")
    whole = t["changes"]
    assert out == (
        "summary for package export-csv: the final approval\n"
        "changed files: 1 (1 added, 0 changed, 0 removed)\n"
        "risky kinds of file: none found. This is a fixed list and can miss a file.\n"
        "package review: recorded\n"
        "security screen: clear\n"
        "closer security review: not needed\n"
        "privacy read: not needed\n"
        "checks that sent work back: none\n"
        "builds that changed nothing after a check sent them back, or after a change to what was agreed: 0\n"
        "checks begun again without recording their result: 0\n"
        "steps begun again without checking Masterwork's working files: 0\n"
        "documents drafted: 1\n"
        "decision records drafted: 1\n"
        "whole change record at %s/package/changes-%d.json\n"
        "whole change record sha256 %s\n"
        "package record at %s/package/before-%d.json\n"
        "package record sha256 %s\n"
        "since %s\n" % (FACTORY, whole["step"], whole["sha256"], FACTORY, t["before"]["step"], t["before"]["sha256"],
                        since))
    for leaked in (MARKER, "PRODUCT.md", "use-csv", "src/app.py"):
        assert leaked not in out


def test_summary_is_refused_away_from_the_final_approval(started):
    assert refused(started, "production", "summary", SLUG) == (
        "package export-csv is not waiting for its final approval, so there is no summary. mw production status "
        "export-csv shows where the run stands.")


def test_the_final_approval_needs_the_value_printed_with_what_was_shown(at_gate):
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve",
                   "--note", "Yes.") == (
        "approving the final approval needs --since <value>, the value that mw production summary export-csv "
        "printed with what the person was shown. If you have lost it, run mw production summary export-csv again, "
        "show the person what it says again, and ask again.")
    assert record(at_gate)["gates"] == []


def test_the_final_approval_is_refused_when_the_package_folder_moved(at_gate):
    _, since = summary(at_gate)
    (package.dir_for(at_gate, SLUG) / "integrator" / "package").mkdir(parents=True, exist_ok=True)
    (package.dir_for(at_gate, SLUG) / "integrator" / "package" / "late.md").write_text("late\n")
    out = refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.",
                  "--since", since)
    assert out == (
        "production changed after the summary was printed, so what the person was shown is not what is there now, "
        "and nothing was recorded. Stop. Run no other mw command, and tell the person what this says; they decide "
        "what happens next.\n"
        "To run the final checks again: mw production answer export-csv package human-approval reject --reopen "
        "package --note '<why>'\n"
        "To drop the work: mw package abandon export-csv")


def test_the_final_approval_is_refused_when_built_code_changed_after_the_security_stage(at_gate):
    _, since = summary(at_gate)
    touch(at_gate, "package")
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.",
                   "--since", since).startswith("the files under the plan's Touches changed after the final checks")


def test_a_draft_changed_after_the_integration_refuses_the_summary_and_the_approval(at_gate):
    _, since = summary(at_gate)
    draft(at_gate, "canon/PRODUCT.md", "# Product, changed\n")
    expected = ("a draft changed after the final checks read it, so what would be written is not what the person was "
                "shown: PRODUCT.md. Put the file back as it was.\n"
                "Or have the drafts redone: mw production answer export-csv package human-approval reject --reopen "
                "package --note '<why>'")
    assert refused(at_gate, "production", "summary", SLUG) == expected
    # the approval checks the value first: the change moved the package folder after the summary was printed
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "approve", "--note", "Yes.",
                   "--since", since).startswith("production changed after the summary was printed")


def test_a_draft_finishing_would_refuse_is_refused_before_the_integrator_works(started):
    built(started)
    closing(started, "package-review", "pass")
    draft(started, "canon/PRODUCT.md", "# Product in %s\n" % started)
    assert refused(started, "production", "dispatch", SLUG) == (
        "1 problem in the drafts of package export-csv, so nothing was recorded.\n"
        "draft problem: the full path of the project folder, in PRODUCT.md, line 1\n"
        "Ask the Role that owns each document to redo its draft without these problems, then run mw production "
        "dispatch export-csv again.")


def test_a_decision_draft_finishing_would_refuse_is_refused_at_the_integrators_pass(started):
    # The approval and the summary run the same checks; a draft can only reach them unchanged through this pass.
    built(started)
    closing(started, "package-review", "pass")
    _, since = dispatch(started)
    draft(started, "adrs/01-no-title.md", "---\nstatus: accepted\n---\nBody.\n")
    art(started, "package", "integration", step_of(started, "package"))
    assert refused(started, "production", "pass", SLUG, "package", "integration", "--since", since) == (
        "decision draft adrs/01-no-title.md has no title: add a title to its frontmatter")
    assert task_record(started, "package")["stage"] == "integration"


def test_a_decision_draft_whose_header_cannot_be_read_is_named_by_line_only(started):
    built(started)
    closing(started, "package-review", "pass")
    draft(started, "adrs/Odd %s.md" % MARKER, "---\ntitle: [%s\n---\nBody.\n" % MARKER)
    out = refused(started, "production", "dispatch", SLUG)
    assert MARKER not in out and "a draft whose name cannot be shown" in out


def test_an_agent_settings_change_at_the_final_approval_can_be_accepted(at_gate):
    (at_gate / "CLAUDE.md").write_text("the person's own setting\n")
    out = refused(at_gate, "production", "summary", SLUG)
    assert out.startswith("1 agent settings file changed since the final checks began")
    sha = next(line for line in out.splitlines() if line.startswith("record sha256 "))[len("record sha256 "):]
    said = ok(at_gate, "production", "accept-change", SLUG, "package", "human-approval", sha,
              "--since", since_of(out + "\n"), "--note", "The human said they changed it.")
    assert said.startswith("accepted the person's own change for task package, stage human-approval")
    summary(at_gate)


def test_an_agent_settings_change_during_the_final_checks_refuses_dispatch_with_a_since_value(started):
    built(started)
    (started / "CLAUDE.md").write_text("the person's own setting\n")
    out = refused(started, "production", "dispatch", SLUG)
    assert out.startswith("1 agent settings file changed since the final checks began")
    since_of(out + "\n")


def test_summary_runs_recheck(at_gate):
    f = at_gate / where("package", "package-review")
    f.write_text(f.read_text() + "\nchanged later\n")
    assert "has changed since it was accepted" in refused(at_gate, "production", "summary", SLUG)


def test_the_final_approval_records_what_it_covered_and_no_identity(at_gate):
    covers = task_record(at_gate, "package")["before"]["sha256"]
    out = approve_final(at_gate)
    assert out.startswith("recorded G-001: approved package/human-approval. Production is complete")
    entry = log(at_gate).split("## G-001: approved package/human-approval\n")[1]
    assert "- Covers: package record sha256 %s\n" % covers in entry
    for identity in ("Test User", "test@example.com"):
        assert identity not in log(at_gate) and identity not in (package.dir_for(at_gate, SLUG) / "package.md").read_text()


# --- withdrawing an approval, and finishing ---

def test_an_approval_can_be_withdrawn_before_finishing(at_gate):
    approve_final(at_gate)
    out = ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "Not yet.",
             "--reopen", "package")
    assert out.startswith("recorded G-002: rejected package/human-approval; reopened package.")
    assert task_record(at_gate, "package")["stage"] == "package-review"


def test_withdrawing_needs_reopen(at_gate):
    approve_final(at_gate)
    assert refused(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject",
                   "--note", "No.").startswith("rejecting the final approval must say which tasks to redo")


def test_after_a_withdrawal_finishing_is_refused_until_a_new_approval(at_gate):
    approve_final(at_gate)
    ok(at_gate, "production", "answer", SLUG, "package", "human-approval", "reject", "--note", "No.",
       "--reopen", "package")
    assert refused(at_gate, "package", "finish", SLUG).startswith("package export-csv is still in production")


def test_finishing_after_production_copies_exactly_the_approved_drafts(at_gate):
    approve_final(at_gate)
    out = ok(at_gate, "package", "finish", SLUG)
    assert "finished package export-csv." in out
    assert (at_gate / "masterwork" / "canon" / "PRODUCT.md").read_text() == "# Product\n"
    assert (at_gate / "masterwork" / "canon" / "decisions" / "0001-use-csv.md").is_file()


def test_finishing_refuses_a_draft_not_as_approved(at_gate):
    approve_final(at_gate)
    draft(at_gate, "adrs/02-another.md", ADR.replace("Use CSV", "Another"))
    assert refused(at_gate, "package", "finish", SLUG) == (
        "a draft changed after the final checks read it, so what would be written is not what the person was "
        "shown: 02-another.md. Put the file back as it was.\n"
        "Or have the drafts redone: mw production answer export-csv package human-approval reject --reopen package "
        "--note '<why>'")
    assert not (at_gate / "masterwork" / "canon" / "PRODUCT.md").exists()


# --- a change the person made themselves ---

def test_accept_change_takes_a_commit_at_the_final_approval(at_gate):
    git(at_gate, "commit", "-q", "--allow-empty", "-m", "the person's own")
    out = refused(at_gate, "production", "summary", SLUG)
    assert out.startswith("git changed in 1 way while task package was being worked on: commits and branches.")
    sha = next(line for line in out.splitlines() if line.startswith("record sha256 "))[len("record sha256 "):]
    since = since_of(out + "\n")  # the refusal gives the value an acceptance needs
    said = ok(at_gate, "production", "accept-change", SLUG, "package", "human-approval", sha, "--since", since,
              "--note", "The human said they made the commit.")
    assert said.startswith("accepted the person's own change for task package, stage human-approval")
    summary(at_gate)


def test_accept_change_at_the_final_approval_needs_the_summary_value(at_gate):
    assert refused(at_gate, "production", "accept-change", SLUG, "package", "human-approval", "a" * 64,
                   "--note", "Theirs.").startswith("mw production accept-change needs --since <value>")


# --- the since value ---

def test_the_since_value_from_summary_is_written_to_no_file(at_gate):
    _, since = summary(at_gate)
    approve_final(at_gate)
    text = "".join(f.read_text(errors="replace") for f in package.dir_for(at_gate, SLUG).rglob("*") if f.is_file())
    assert since not in text
    assert since not in ok(at_gate, "production", "status", SLUG)


def test_no_closing_output_holds_a_symbol_run_a_pipe_or_an_ellipsis(at_gate):
    out, _ = summary(at_gate)
    for bad in ("|", "==", "...", "—"):
        assert bad not in out
    assert all(not line.endswith(".json.") for line in out.splitlines())


def test_draft_names_that_cannot_be_shown_are_not_shown(at_gate):
    draft(at_gate, "adrs/Weird %s.md" % MARKER, ADR)
    out = refused(at_gate, "production", "summary", SLUG)
    assert MARKER not in out and drafts.UNSHOWN in out


def test_an_email_address_in_a_draft_is_refused_before_the_integrator_works(started):
    built(started)
    closing(started, "package-review", "pass")
    draft(started, "canon/PRODUCT.md", "# Product\nWrite to someone%smail.zz.\n" % "@")
    assert refused(started, "production", "dispatch", SLUG) == (
        "1 problem in the drafts of package export-csv, so nothing was recorded.\n"
        "draft problem: an email address, in PRODUCT.md, line 2\n"
        "Where a draft holds an email address, say what kind it is and where to find it, instead of copying it. "
        "An address at example.com is allowed as a made-up example.\n"
        "Ask the Role that owns each document to redo its draft without these problems, then run mw production "
        "dispatch export-csv again.")


def test_an_email_address_added_after_the_integration_is_refused_at_the_summary(at_gate):
    summary(at_gate)
    draft(at_gate, "canon/PRODUCT.md", "# Product\nWrite to someone%smail.zz.\n" % "@")
    out = refused(at_gate, "production", "summary", SLUG)
    assert "mail.zz" not in out and "someone" not in out


# --- the name in git's settings: read once per command, and only by the draft checks ---

def test_the_name_is_read_once_per_command_and_only_by_the_draft_checks(started, monkeypatch):
    import hashlib

    from conftest import run_mw
    from masterwork import gitops, hooks

    name = "Quill Zzmarkerzz"  # made up, with a marker in it
    monkeypatch.setenv("GIT_AUTHOR_NAME", name)
    real, calls = gitops.run, []

    def spy(root, *args):
        calls.append(args)
        return real(root, *args)

    monkeypatch.setattr(gitops, "run", spy)
    outputs = []

    def reads(do):
        calls.clear()
        outputs.append(do())
        return sum(1 for args in calls if args[0] == "var")

    built(started)
    closing(started, "package-review", "pass")
    draft(started, "canon/PRODUCT.md", "# Product\n")
    draft(started, "adrs/01-use-csv.md", ADR)
    assert [args for args in calls if args[0] == "var"] == []  # no draft check yet, no name read
    assert reads(lambda: dispatch(started)[0]) == 1  # the Integrator's dispatch
    since = since_of(outputs[-1])
    art(started, "package", "integration", step_of(started, "package"))
    assert reads(lambda: ok(started, "production", "pass", SLUG, "package", "integration", "--since", since)) == 1
    assert reads(lambda: dispatch(started)[0]) == 0  # the quick screen's dispatch: the drafts' hashes only
    since = since_of(outputs[-1])
    art(started, "package", "security-screen", step_of(started, "package"), extra="screen: clear\n")
    assert reads(lambda: ok(started, "production", "pass", SLUG, "package", "security-screen", "--since",
                            since)) == 0
    assert reads(lambda: ok(started, "production", "status", SLUG)) == 0
    assert reads(lambda: summary(started)[0]) == 1
    since = since_of(outputs[-1])
    assert reads(lambda: ok(started, "production", "answer", SLUG, "package", "human-approval", "approve", "--note",
                            "Asked; the human said yes.", "--since", since)) == 1
    assert reads(lambda: run_mw(started, "package", "status", SLUG)[1]) == 0
    assert reads(lambda: run_mw(started, "migrate", "check")[1]) == 0
    assert reads(lambda: str(hooks.on_session_start({"hook_event_name": "SessionStart", "cwd": str(started)}))) == 0
    assert reads(lambda: ok(started, "package", "finish", SLUG)) == 1
    assert all(args == ("var", "GIT_AUTHOR_IDENT") for args in calls if args[0] == "var")
    secret = hashlib.sha256(name.encode("utf-8")).hexdigest()
    written = b"".join(f.read_bytes() for f in started.rglob("*") if f.is_file() and not f.is_symlink()
                       and ".git" not in f.relative_to(started).parts)
    for part in (name, "Zzmarkerzz", secret):
        assert part not in "".join(outputs) and part.encode("utf-8") not in written


def test_a_draft_that_cannot_be_read_after_the_integration_is_still_refused(at_gate, tmp_path_factory):
    # The final checks compare the drafts' hashes without re-running the content checks; a draft that cannot be
    # read at all is still refused by what reading found.
    outside = tmp_path_factory.mktemp("outside") / "PRODUCT.md"
    outside.write_text("# Product\n", encoding="utf-8")
    f = package.dir_for(at_gate, SLUG) / "canon" / "PRODUCT.md"
    f.unlink()
    f.symlink_to(outside)
    assert refused(at_gate, "production", "summary", SLUG) == (
        "1 problem in the drafts of package export-csv, so nothing was recorded.\n"
        "draft problem: PRODUCT.md is a symbolic link or not a regular file\n"
        "Ask the Role that owns each document to redo its draft without these problems, then run mw production "
        "summary export-csv again.")


PERSON_SENT = ("The person sent this work back at the final approval. Their reason is not given to you; your card and "
               "the spec are what the work must meet.")


def test_a_build_sent_back_by_the_person_is_told_so_and_given_no_report(at_gate):
    """Full live set, 2026-12-03: after the person's rejection the Engineer was not told its task had been sent back,
    so it would not say built: nothing. The dispatch says who sent it back; the person's reason stays in the
    decision log, which no Role reads."""
    reject(at_gate, "store")
    out, _ = dispatch(at_gate)
    text = dispatch_text(out)
    assert PERSON_SENT in text and "A final check sent work back" not in text
    assert text.index("Your card is at ") < text.index(PERSON_SENT)


def test_only_a_build_is_told_who_sent_the_work_back(at_gate):
    reject(at_gate, "store")
    nothing_build(at_gate, "store")
    test_out, review_out = checked(at_gate, "store")
    assert PERSON_SENT not in dispatch_text(test_out) and PERSON_SENT not in dispatch_text(review_out)
