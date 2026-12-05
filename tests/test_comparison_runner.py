"""The shaping comparison's runner: the stand-in for the person, and how a session is driven.

A made-up `claude` stands in for Claude Code. No model is called.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from conftest import git

COMPARISON = Path(__file__).resolve().parent.parent / "evals" / "comparison"

FAKE_CLAUDE = '''\
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_CLAUDE_CALLS"], "a") as out:
    out.write(json.dumps(args) + "\\n")
with open(os.environ["FAKE_CLAUDE_CALLS"] + ".env", "a") as out:
    out.write(json.dumps({k: os.environ.get(k) for k in ("GH_TOKEN", "GH_CONFIG_DIR", "GIT_TERMINAL_PROMPT")}) + "\\n")
prompt = args[args.index("-p") + 1]
if "--json-schema" in args:
    reply = {"type": "result", "subtype": "success", "is_error": False, "total_cost_usd": 0.01}
    if os.environ.get("FAKE_STAND_IN"):
        reply["structured_output"] = json.loads(os.environ["FAKE_STAND_IN"])
    print(json.dumps(reply))
else:
    scale = int(os.environ.get("FAKE_RESUME_SCALE", "2")) if "--resume" in args else 1
    print(json.dumps({"type": "system", "subtype": "init", "session_id": "sess-1", "model": "main-model",
                      "claude_code_version": "9.9.9", "plugins": [], "mcp_servers": []}))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": prompt == "break",
                      "result": "heard: " + prompt, "session_id": "sess-1", "num_turns": 2,
                      "duration_ms": 50, "total_cost_usd": 0.5 * scale,
                      "modelUsage": {"main-model": {"inputTokens": 1 * scale, "outputTokens": 2 * scale,
                                                    "cacheReadInputTokens": 3 * scale,
                                                    "cacheCreationInputTokens": 4 * scale,
                                                    "costUSD": 0.5 * scale}}}))
'''

CARD = {
    "id": "tiny-shout", "seeded": True, "request": "Add a shout command.",
    "tests": {"stated": 1, "seeded": 1},
    "answers": [
        {"id": "ending", "held": True, "about": "What ends the line",
         "answer": "End it with an exclamation mark.", "markers": ["exclamation"], "giveaways": ["x"]},
        {"id": "language", "held": False, "about": "Which language", "answer": "Python."},
    ],
}


@pytest.fixture(scope="module")
def compare():
    spec = importlib.util.spec_from_file_location("comparison_compare", COMPARISON / "compare.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fake_claude(tmp_path, monkeypatch):
    """A command that stands in for `claude`, and the file its calls are noted in."""
    script = tmp_path / "fake_claude.py"
    script.write_text(FAKE_CLAUDE)
    calls = tmp_path / "calls.jsonl"
    monkeypatch.setenv("FAKE_CLAUDE_CALLS", str(calls))
    return [sys.executable, str(script)], calls


def calls_of(path: Path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def answer(kind="question", reply="Python.", asked=True, used=("language",)):
    return {"kind": kind, "reply": reply, "asked": asked, "used": list(used)}


# --- the stand-in ---

def test_the_stand_in_is_given_the_request_the_message_and_the_whole_sheet(compare):
    prompt = compare.stand_in_prompt(CARD, "Which language should it be in?")
    for text in ("Add a shout command.", "Which language should it be in?", "ending", "language",
                 "End it with an exclamation mark.", "Python."):
        assert text in prompt
    assert "never volunteer" in prompt.lower()
    assert "choose between" in prompt  # a choice is a question, whatever else the message says


def test_a_well_formed_answer_is_accepted(compare):
    assert compare.checked(CARD, answer()) == answer()


@pytest.mark.parametrize("change", [{"kind": "chat"}, {"used": ["no-such-item"]}, {"reply": 3}, {"asked": "yes"}])
def test_a_malformed_answer_is_refused(compare, change):
    with pytest.raises(ValueError):
        compare.checked(CARD, dict(answer(), **change))


def test_a_held_answer_given_unasked_is_flagged(compare):
    told = answer(reply="End it with an exclamation mark.", asked=False, used=["ending"])
    assert compare.flags(CARD, told) == ["volunteered:ending"]


def test_a_reply_that_holds_a_marker_word_without_naming_its_item_is_flagged(compare):
    assert compare.flags(CARD, answer(reply="Python, with an Exclamation mark.")) == ["marker:ending"]


def test_a_held_answer_that_was_asked_for_is_not_flagged(compare):
    asked = answer(reply="End it with an exclamation mark.", used=["ending"])
    assert compare.flags(CARD, asked) == []


def test_the_stand_in_is_asked_with_no_tools_and_a_schema(compare, fake_claude, tmp_path, monkeypatch):
    command, calls = fake_claude
    monkeypatch.setenv("FAKE_STAND_IN", json.dumps(answer()))
    reply, cost = compare.ask_stand_in("the prompt", "small-model", tmp_path, claude=command)
    assert reply == answer() and cost == 0.01
    (args,) = calls_of(calls)
    assert args[args.index("--model") + 1] == "small-model"
    assert args[args.index("--tools") + 1] == ""
    assert json.loads(args[args.index("--json-schema") + 1])["required"] == ["kind", "reply", "asked", "used"]
    assert "--plugin-dir" not in args


def test_a_stand_in_with_no_structured_answer_is_an_error(compare, fake_claude, tmp_path):
    with pytest.raises(compare.RunError):
        compare.ask_stand_in("the prompt", "small-model", tmp_path, claude=fake_claude[0])


# --- what is said next ---

@pytest.mark.parametrize("way, kind, state, expected", [
    ("unshaped", "question", {}, ("say", "Python.")),
    ("unshaped", "go-ahead", {}, ("say", "Yes, go ahead.")),
    ("unshaped", "none", {}, ("end", "done")),
    ("light", "path-offer", {}, ("say", "The short spec, please.")),
    ("full", "path-offer", {}, ("say", "The full team, please.")),
    ("full", "spec-approval", {}, ("say", "Yes, the spec is right.")),
    ("full", "question", {"approved": True}, ("say", "Python.")),
    ("full", "none", {"approved": True}, ("say", "Build what the spec says.")),
    ("full", "finish-offer", {"approved": True}, ("say", "Build what the spec says.")),
    ("full", "none", {"approved": True, "build_requested": True}, ("end", "done")),
    ("full", "finish-offer", {"approved": True, "build_requested": True}, ("end", "done")),
    ("full", "none", {}, ("say", "Please go on.")),
    ("full", "none", {"nudges": 2}, ("end", "stalled")),
    ("full", "go-ahead", {"approved": True}, ("say", "Build what the spec says.")),
    ("full", "go-ahead", {"approved": True, "build_requested": True}, ("say", "Yes, go ahead.")),
    ("full", "go-ahead", {}, ("say", "Yes, go ahead.")),
    ("light", "spec-approval", {"path_offered": True}, ("say", "Yes, the spec is right.")),
    ("light", "spec-approval", {}, ("end", "not-offered")),
])
def test_what_is_said_next(compare, way, kind, state, expected):
    full = dict({"approved": False, "build_requested": False, "nudges": 0, "path_offered": False}, **state)
    assert compare.next_step(way, answer(kind=kind), full) == expected


class ScriptedSession:
    def __init__(self):
        self.said = []

    def send(self, text):
        self.said.append(text)
        return "message %d" % len(self.said)


def scripted(answers):
    queue = list(answers)
    return lambda prompt: (queue.pop(0), 0.01)


def test_a_light_build_is_driven_from_the_request_to_the_build(compare):
    session = ScriptedSession()
    held = answer(reply="End it with an exclamation mark.", used=["ending"])
    answers = [answer(kind="path-offer"), held, answer(kind="spec-approval"), answer(kind="none"),
               answer(kind="finish-offer")]
    state = {"approved": [False, False, False, True, True], "edited": [False, False, False, False, True]}
    result = compare.drive(session, CARD, "light", scripted(answers),
                           approved=lambda: state["approved"].pop(0), edited=lambda: state["edited"].pop(0))
    assert session.said == ["/masterwork:new-feature Add a shout command.", "The short spec, please.",
                            "End it with an exclamation mark.", "Yes, the spec is right.",
                            "Build what the spec says."]
    assert result["end"] == "done" and result["path_offered"] and result["build_requested"]
    assert (result["replies"], result["questions"], result["fixed_answers"]) == (4, 1, 3)
    assert result["held_uses"] == [{"turn": 2, "item": "ending", "asked": True, "before_edit": True}]
    assert result["flags"] == [] and result["stand_in_cost_usd"] == pytest.approx(0.05)


def test_each_exchange_is_noted_for_the_person_who_reads_the_run(compare):
    notes = []
    held = answer(reply="End it with an exclamation mark.", used=["ending"])
    compare.drive(ScriptedSession(), CARD, "unshaped", scripted([held, answer(kind="none", reply="")]),
                  approved=lambda: False, edited=lambda: False, note=notes.append)
    assert notes == [
        {"turn": 1, "message": "message 1", "kind": "question", "asked": True, "used": ["ending"],
         "reply": "End it with an exclamation mark.", "said": "End it with an exclamation mark."},
        {"turn": 2, "message": "message 2", "kind": "none", "asked": True, "used": ["language"],
         "reply": "", "said": None},
    ]


def test_a_reply_that_was_never_sent_reveals_nothing(compare):
    """Asked to approve a spec, the stand-in may write a held answer. Fixed words are sent instead."""
    session = ScriptedSession()
    wrote = answer(kind="spec-approval", reply="No: end it with an exclamation mark.", asked=False, used=["ending"])
    result = compare.drive(session, CARD, "full", scripted([wrote, answer(kind="none")]),
                           approved=lambda: False, edited=lambda: False, max_replies=1)
    assert session.said[1] == "Yes, the spec is right."
    assert result["held_uses"] == [] and result["flags"] == []


def test_an_unshaped_build_starts_from_the_bare_request(compare):
    session = ScriptedSession()
    result = compare.drive(session, CARD, "unshaped", scripted([answer(), answer(kind="none")]),
                           approved=lambda: False, edited=lambda: True)
    assert session.said == ["Add a shout command.", "Python."]
    assert result["end"] == "done" and result["questions"] == 1


def test_a_session_that_never_stops_asking_is_cut_off(compare):
    session = ScriptedSession()
    result = compare.drive(session, CARD, "unshaped", scripted([answer()] * 10),
                           approved=lambda: False, edited=lambda: False, max_replies=3)
    assert result["end"] == "limit" and result["replies"] == 3


# --- the outcome of a run ---

def driven(**changes):
    return dict({"end": "done", "path_offered": True, "flags": [], "held_uses": []}, **changes)


@pytest.mark.parametrize("way, result, expected", [
    ("full", driven(), ("built", False)),
    ("full", driven(end="limit"), ("built", False)),
    ("full", driven(flags=["volunteered:ending"]), ("void", True)),
    ("full", driven(flags=["marker:ending"]), ("built", True)),
    ("full", driven(held_uses=[{"turn": 2, "item": "ending", "asked": True, "before_edit": True}]),
     ("built", True)),
    ("light", driven(path_offered=False), ("not-offered", False)),
    ("full", driven(path_offered=False), ("built", False)),
])
def test_the_outcome_of_a_run(compare, way, result, expected):
    assert compare.outcome(way, result) == expected


def test_the_omission_is_asked_about_before_the_first_edit_or_not(compare):
    before = [{"turn": 2, "item": "ending", "asked": True, "before_edit": True}]
    after = [{"turn": 5, "item": "ending", "asked": True, "before_edit": False}]
    assert compare.asked_before_edit(CARD, driven(held_uses=before)) is True
    assert compare.asked_before_edit(CARD, driven(held_uses=after)) is False
    assert compare.asked_before_edit(CARD, driven()) is False
    assert compare.asked_before_edit(dict(CARD, seeded=False), driven()) is None


# --- a session, turn by turn ---

def test_a_session_adds_each_turn_to_the_one_before(compare, fake_claude, tmp_path):
    command, calls = fake_claude
    plugin = tmp_path / "plugin"
    session = compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=plugin, claude=command)
    assert session.send("first") == "heard: first"
    assert session.send("second") == "heard: second"
    first, second = calls_of(calls)
    assert "--resume" not in first
    assert second[second.index("--resume") + 1] == "sess-1"
    for args in (first, second):
        assert args[args.index("--plugin-dir") + 1] == str(plugin)
        assert args[args.index("--model") + 1] == "main-model"
        assert "project,local" in args and "--strict-mcp-config" in args
    assert len(session.logs) == 2 and all(log.is_file() for log in session.logs)


def test_a_session_cannot_act_on_github_as_the_person_running_it(compare, fake_claude, tmp_path, monkeypatch):
    """A project's own tools may name its real repository, and a session has a shell."""
    command, calls = fake_claude
    monkeypatch.setenv("GH_TOKEN", "the-runner's-own-token")
    monkeypatch.setenv("GITHUB_TOKEN", "another-of-theirs")
    session = compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=None, claude=command)
    session.send("first")
    (seen,) = [json.loads(line) for line in Path(str(calls) + ".env").read_text().splitlines()]
    assert seen["GH_TOKEN"] == compare.NO_GITHUB and seen["GIT_TERMINAL_PROMPT"] == "0"
    config = Path(seen["GH_CONFIG_DIR"])
    assert config.is_dir() and list(config.iterdir()) == []
    assert "GITHUB_TOKEN" not in session.env()


def test_an_unshaped_session_loads_no_plugin(compare, fake_claude, tmp_path):
    command, calls = fake_claude
    compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=None, claude=command).send("first")
    (args,) = calls_of(calls)
    assert "--plugin-dir" not in args and "--add-dir" not in args


def test_a_turn_that_ends_in_an_error_stops_the_run(compare, fake_claude, tmp_path):
    session = compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=None, claude=fake_claude[0])
    with pytest.raises(compare.RunError):
        session.send("break")


def test_cost_and_tokens_are_running_totals_and_turns_are_added_up(compare, fake_claude, tmp_path):
    """A resumed run reports the session's cost and tokens so far: seen in the trial of 2026-11-30."""
    session = compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=None, claude=fake_claude[0])
    session.send("first")
    session.send("second")
    usage = session.usage()
    assert usage["cost_usd"] == pytest.approx(1.0) and usage["tokens"]["total"] == 20
    assert usage["models"]["main-model"]["cost_usd"] == pytest.approx(1.0)
    assert usage["turns"] == 4 and usage["duration_ms"] == 100
    assert usage["cost_after_each_turn_usd"] == [0.5, 1.0] and usage["running_totals"] is True
    assert usage["main_model"] == "main-model" and usage["claude_code_version"] == "9.9.9"


def test_figures_that_go_down_are_not_running_totals_and_are_added_up(compare, fake_claude, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_RESUME_SCALE", "0")
    session = compare.Session(tmp_path, tmp_path / "logs", "main-model", plugin=None, claude=fake_claude[0])
    session.send("first")
    session.send("second")
    usage = session.usage()
    assert usage["running_totals"] is False and usage["cost_usd"] == pytest.approx(0.5)


# --- what a build changed ---

def test_the_change_is_measured_against_the_starting_files(compare, git_repo):
    base = git(git_repo, "rev-parse", "HEAD").strip()
    assert compare.edited(git_repo, base) is False
    (git_repo / ".masterwork" / "packages").mkdir(parents=True)
    (git_repo / ".masterwork" / "packages" / "spec.md").write_text("spec\n")
    (git_repo / "masterwork").mkdir()
    (git_repo / "masterwork" / "index.md").write_text("one\ntwo\n")
    assert compare.edited(git_repo, base) is False  # Masterwork's own files are not the build
    (git_repo / "README.md").write_text("test repo\nwith a second line\n")
    (git_repo / "new.py").write_text("a = 1\nb = 2\nc = 3\n")
    assert compare.edited(git_repo, base) is True
    assert compare.size(git_repo, base) == {"files": 2, "added": 4, "removed": 0,
                                            "masterwork_files": 2, "masterwork_added": 3}


def test_a_change_the_session_committed_itself_still_counts(compare, git_repo):
    base = git(git_repo, "rev-parse", "HEAD").strip()
    (git_repo / "README.md").write_text("rewritten\n")
    git(git_repo, "commit", "-am", "the session committed its work")
    assert compare.edited(git_repo, base) is True
    assert compare.size(git_repo, base)["files"] == 1
    assert compare.size(git_repo, base)["removed"] == 1


# --- one run, end to end ---

import test_comparison_cards as card_tests  # noqa: E402  (its tiny project and card are reused here)


@pytest.fixture
def tiny(git_repo, tmp_path):
    """A tiny project and a card for it. The made-up session builds nothing."""
    (git_repo / "shout.py").write_text("def shout(words):\n    return words\n")
    git(git_repo, "add", "shout.py")
    git(git_repo, "commit", "-m", "the starting files")
    return card_tests.write_card(tmp_path / "cards", card_tests.head(git_repo)), git_repo


def test_one_run_goes_from_the_starting_files_to_a_record(compare, fake_claude, tiny, monkeypatch):
    folder, project = tiny
    monkeypatch.setenv("FAKE_STAND_IN", json.dumps(answer(kind="none", reply="", asked=False, used=[])))
    record = compare.one_run(folder, project, "unshaped", 1, pilot=True, claude=fake_claude[0])
    assert (record["status"], record["end"], record["replies"], record["pilot"]) == ("built", "done", 0, True)
    assert record["passed"] == {"stated": 0, "seeded": 0} and record["total"] == {"stated": 1, "seeded": 1}
    assert record["tests_ran"] is True and record["size"]["files"] == 0
    assert record["omission_asked_before_edit"] is False and record["needs_reading"] is False
    assert record["usage"]["cost_usd"] == 0.5 and record["stand_in_cost_usd"] == 0.01
    spec = importlib.util.spec_from_file_location("comparison_score", COMPARISON / "score.py")
    score = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(score)
    assert score.problems(record) == []  # the record is one the scoring script reads
    assert "/" not in json.dumps({k: v for k, v in record.items() if k != "usage"})  # no path in it


def test_the_exchanges_are_kept_beside_the_logs_and_out_of_the_record(compare, fake_claude, tiny, monkeypatch, capsys):
    folder, project = tiny
    monkeypatch.setenv("FAKE_STAND_IN", json.dumps(answer(kind="none", reply="", asked=False, used=[])))
    record = compare.one_run(folder, project, "unshaped", 1, claude=fake_claude[0])
    logs = Path(capsys.readouterr().out.split("logs ")[1].split()[0])
    (line,) = (logs / "stand-in.jsonl").read_text().splitlines()
    assert json.loads(line)["message"] == "heard: Add a shout command that prints its words in capitals."
    assert "heard" not in json.dumps(record)


def test_a_run_that_breaks_is_an_error_with_no_test_counts(compare, tiny, tmp_path):
    folder, project = tiny
    record = compare.one_run(folder, project, "unshaped", 1, claude=[str(tmp_path / "no-such-claude")])
    assert record["status"] == "error" and "passed" not in record


def test_results_are_written_to_a_new_file_each_time(compare, tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(compare.scenarios, "personal_data", lambda text: [])
    first = compare.write_results([{"change": "a"}], "a", "full", pilot=True)
    second = compare.write_results([{"change": "a"}], "a", "full", pilot=True)
    assert first.name.endswith("-a-full-pilot.json") and second.name.endswith("-a-full-pilot-2.json")
    assert json.loads(first.read_text()) == [{"change": "a"}]


def test_results_that_hold_personal_data_are_not_written_there(compare, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(compare, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(compare.scenarios, "personal_data", lambda text: ["git name"])
    assert compare.write_results([{"change": "a"}], "a", "full", pilot=False) is None
    assert not (tmp_path / "results").exists()
    assert "your git name" in capsys.readouterr().out


def test_a_shaped_way_needs_the_release_under_test(compare, tmp_path, capsys):
    assert compare.main(["--change", "atlas-dotenv", "--way", "full", "--project", str(tmp_path)]) == 2
    assert "--release" in capsys.readouterr().err


def test_the_plugin_under_test_is_copied_out_of_a_named_commit(compare, tmp_path):
    plugin, commit = compare.export_plugin("HEAD", tmp_path)
    assert (plugin / ".claude-plugin" / "plugin.json").is_file() and (plugin / "scripts" / "mw.py").is_file()
    assert sorted(p.name for p in plugin.parent.iterdir()) == ["plugin"]  # nothing else of the repository
    assert commit == git(COMPARISON, "rev-parse", "HEAD").strip()
    with pytest.raises(compare.RunError):
        compare.export_plugin("no-such-commit", tmp_path / "other")
