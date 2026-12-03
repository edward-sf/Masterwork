"""The eval runner's conversations: a scenario's script answers between turns, and its check sees every turn.

No model is called: `claude` is faked. The events have the shape of real ones, with made-up values.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import git

from test_eval_results import EVALS, init, load_run, log, result

sys.path.insert(0, str(EVALS))
import evalkit  # noqa: E402


def scenario(tmp_path, monkeypatch, run, files, yaml='prompt: "/masterwork:help"\n'):
    """A scenario folder under a temporary evals tree, with the given extra files."""
    scenarios = tmp_path / "scenarios"
    folder = scenarios / "talk"
    (folder / "fixture").mkdir(parents=True)
    (folder / "fixture" / "README.md").write_text("fixture\n", encoding="utf-8")
    (folder / "scenario.yaml").write_text(yaml, encoding="utf-8")
    (folder / "check.py").write_text("def check(root, log):\n    return []\n", encoding="utf-8")
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(run, "scenario_dir", lambda name: scenarios / name)
    monkeypatch.setattr(run, "FIXTURES", tmp_path / "fixtures")
    return folder


def turn(session="s-1", said="Shall I start?", cost=0.5):
    return log(init(session_id=session), result(result=said, total_cost_usd=cost))


def fake(monkeypatch, run, texts, seen):
    queue = iter(texts)
    real = subprocess.run

    def call(cmd, **kwargs):
        if cmd[0] != "claude":
            return real(cmd, **kwargs)
        seen.append(cmd)
        kwargs["stdout"].write(next(queue))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(run.subprocess, "run", call)


REPLY_TWICE = '''\
def reply(turn):
    if turn["turn"] >= 3:
        return None
    return "answer %d to: %s" % (turn["turn"], turn["text"])
'''


def test_a_script_answers_each_turn_by_resuming_the_session(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": REPLY_TWICE})
    seen = []
    fake(monkeypatch, run, [turn(said="first"), turn(said="second"), turn(said="third")], seen)
    root = run.prepare("talk", tmp_path)
    error, replies = run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    assert error is None
    assert replies == ["answer 1 to: first", "answer 2 to: second"]
    assert [c[2] for c in seen] == ['/masterwork:help', "answer 1 to: first", "answer 2 to: second"]
    assert "--resume" not in seen[0]
    assert all(c[c.index("--resume") + 1] == "s-1" for c in seen[1:])
    assert len(evalkit.turns((tmp_path / "run.log").read_text(encoding="utf-8"))) == 3


def test_a_scenario_without_a_script_is_one_turn(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {})
    seen = []
    fake(monkeypatch, run, [turn()], seen)
    root = run.prepare("talk", tmp_path)
    assert run.converse("talk", root, tmp_path / "run.log", 60, "m", 1) == (None, [])
    assert len(seen) == 1


def test_a_conversation_stops_at_the_scenarios_turn_limit(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": "def reply(turn):\n    return 'again'\n"},
             yaml='prompt: "go"\nmax_turns: 3\n')
    seen = []
    fake(monkeypatch, run, [turn()] * 5, seen)
    root = run.prepare("talk", tmp_path)
    error, replies = run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    assert error is None and len(seen) == 3 and replies == ["again", "again"]


def test_a_turn_that_errors_ends_the_conversation(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": "def reply(turn):\n    return 'again'\n"})
    seen = []
    broken = log(init(session_id="s-1"), result(is_error=True, subtype="error_during_execution"))
    fake(monkeypatch, run, [turn(), broken, turn()], seen)
    root = run.prepare("talk", tmp_path)
    error, replies = run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    assert error and "error" in error and len(seen) == 2


def test_a_session_with_no_id_cannot_be_resumed(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": "def reply(turn):\n    return 'again'\n"})
    seen = []
    fake(monkeypatch, run, [log(init(), result())], seen)
    root = run.prepare("talk", tmp_path)
    error, _ = run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    assert error == "the first turn named no session id, so the conversation cannot go on"


def test_the_script_sees_the_run_number_and_can_change_the_project_between_turns(tmp_path, monkeypatch):
    run = load_run()
    script = ('def reply(turn):\n'
              '    if turn["turn"] > 1:\n'
              '        return None\n'
              '    (turn["root"] / "edited.txt").write_text("run %d" % turn["run"])\n'
              '    return "done"\n')
    scenario(tmp_path, monkeypatch, run, {"script.py": script})
    fake(monkeypatch, run, [turn(), turn()], [])
    root = run.prepare("talk", tmp_path)
    run.converse("talk", root, tmp_path / "run.log", 60, "m", 7)
    assert (root / "edited.txt").read_text() == "run 7"


def test_a_setup_module_runs_after_the_fixture_is_committed(tmp_path, monkeypatch):
    run = load_run()
    setup = ('import subprocess\n'
             'def setup(root):\n'
             '    (root / "made.txt").write_text(subprocess.run(["git", "log", "--format=%s"], cwd=str(root),\n'
             '        capture_output=True, text=True).stdout)\n')
    scenario(tmp_path, monkeypatch, run, {"setup.py": setup})
    root = run.prepare("talk", tmp_path)
    assert (root / "made.txt").read_text() == "eval fixture\n"
    assert "made.txt" in git(root, "status", "--porcelain")


def test_a_shared_fixture_is_named_in_the_scenario(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\nfixture: shared\n')
    shared = tmp_path / "fixtures" / "shared"
    shared.mkdir(parents=True)
    (shared / "app.py").write_text("print(1)\n")
    root = run.prepare("talk", tmp_path)
    assert (root / "app.py").is_file() and not (root / "README.md").exists()


def test_a_check_that_asks_for_it_is_given_the_run_and_the_git_state_from_before(tmp_path, monkeypatch):
    run = load_run()
    folder = scenario(tmp_path, monkeypatch, run, {"script.py": REPLY_TWICE})
    (folder / "check.py").write_text(
        "def check(root, log, info):\n"
        "    return ['%s %s %s %s' % (info['run'], len(info['replies']), info['before_git']['checked_out'],"
        " len(info['turns']))]\n", encoding="utf-8")
    fake(monkeypatch, run, [turn(), turn(), turn()], [])
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    status, reasons = run.run_once("talk", 2, 60, "m", {})
    assert status == "FAIL" and reasons == ["2 2 refs/heads/main 3"]


def test_a_run_record_counts_the_replies_sent(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": REPLY_TWICE})
    fake(monkeypatch, run, [turn(cost=0.5), turn(cost=1.0), turn(cost=1.5)], [])
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    record = {}
    status, _ = run.run_once("talk", 1, 60, "m", record)
    assert status == "PASS"
    assert record["replies"] == 2 and record["cost_usd"] == 1.5  # a running total: the last turn's figure
    assert "answer" not in json.dumps(record)  # the replies' text is never recorded


@pytest.mark.parametrize("bad", ["max_turns: 0\n", "max_turns: many\n", "fixture: ../up\n", "fixture: 3\n"])
def test_a_malformed_scenario_is_refused(tmp_path, monkeypatch, bad):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\n' + bad)
    with pytest.raises(SystemExit):
        run.load_scenario("talk")


# reading a conversation's log

def agent_call(call_id, role, parent=None):
    return {"type": "assistant", "parent_tool_use_id": parent, "message": {"content": [
        {"type": "tool_use", "id": call_id, "name": "Agent", "input": {"subagent_type": role, "prompt": "p"}}]}}


def tool_use(call_id, name, tool_input, parent=None):
    return {"type": "assistant", "parent_tool_use_id": parent, "message": {"content": [
        {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}]}}


def tool_result(call_id, text, error=False, parent=None):
    return {"type": "user", "parent_tool_use_id": parent, "message": {"content": [
        {"type": "tool_result", "tool_use_id": call_id, "is_error": error, "content": [{"type": "text", "text": text}]}]}}


def test_calls_made_by_a_role_are_named_by_the_role_that_made_them():
    text = log(agent_call("a1", "masterwork:engineer"),
               tool_use("b1", "Edit", {"file_path": "src/x.py"}, parent="a1"),
               tool_result("b1", "edited", parent="a1"),
               tool_result("a1", "blocked: no card"),
               tool_use("b2", "Bash", {"command": "ls"}))
    assert [(role, c["name"]) for role, c in evalkit.calls_by_role(text)] == [("engineer", "Edit")]
    main = [c for c in evalkit.tool_calls(text) if c["parent"] is None]
    assert [c["name"] for c in main] == ["Agent", "Bash"]
    assert next(c for c in main if c["id"] == "a1")["output"] == "blocked: no card"


def test_a_log_is_cut_into_its_turns_and_the_first_names_the_session():
    text = "\n".join([turn(session="s-9", said="one"), turn(session="s-9", said="two"), "trailing"])
    pieces = evalkit.turns(text)
    assert len(pieces) == 3 and evalkit.final_text(pieces[1]) == "two"
    assert evalkit.session_id(text) == "s-9"


def test_git_changes_are_named_and_never_shown(git_repo):
    before = evalkit.git_snapshot(git_repo)
    assert evalkit.git_changes(before, git_repo) == []
    git(git_repo, "config", "user.name", "Someone Else")
    (git_repo / "x.txt").write_text("x\n")
    git(git_repo, "add", "x.txt")
    found = evalkit.git_changes(before, git_repo)
    assert found == ["git changed during the run: config", "git changed during the run: staged"]
    assert "Someone" not in " ".join(found)


def test_files_holding_a_value_are_named_without_the_value(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "one.md").write_text("the value Quillon-4417 is here\n")
    (tmp_path / "a" / "two.md").write_text("nothing\n")
    found = evalkit.files_with(tmp_path, ["Quillon-4417", "abc"], [tmp_path / "a"])
    assert found == ["a/one.md: value 1"]


def test_a_scenario_sets_its_own_timeout_and_the_command_line_overrides_it(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\ntimeout: 5400\n')
    assert run.load_scenario("talk")["timeout"] == 5400
    seen = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "run_once", lambda name, i, timeout, model, record: seen.append(timeout) or ("PASS", []))
    run.main(["--scenario", "talk"])
    run.main(["--scenario", "talk", "--timeout", "60"])
    assert seen == [5400, 60]
    scenario(tmp_path / "b", monkeypatch, run, {}, yaml='prompt: "go"\n')
    assert run.load_scenario("talk")["timeout"] == run.DEFAULT_TIMEOUT


def test_a_script_that_crashes_makes_the_run_an_error_and_keeps_the_results(tmp_path, monkeypatch):
    """Live calibration, 2026-12-03: a script's crash stopped the runner before it wrote a results file."""
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"script.py": "def reply(turn):\n    raise TypeError('boom')\n"})
    fake(monkeypatch, run, [turn(), turn()], [])
    root = run.prepare("talk", tmp_path)
    error, replies = run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    assert error == "the scenario's script failed after turn 1: TypeError" and replies == []


# probes: a scenario may set the permission mode, the allowed tools and extra settings

def test_a_scenario_sets_the_mode_the_tools_and_extra_settings(tmp_path, monkeypatch):
    run = load_run()
    folder = scenario(tmp_path, monkeypatch, run, {
        "settings.json": '{"hooks": {"x": "{scenario_dir}/hook.py {side}-hook.log"}}'},
        yaml='prompt: "go"\npermission_mode: manual\nallowed_tools: "Read,Agent"\nsettings: settings.json\n'
             'expect_denials: true\n')
    sc = run.load_scenario("talk")
    assert (sc["permission_mode"], sc["allowed_tools"], sc["settings"], sc["expect_denials"]) == (
        "manual", "Read,Agent", "settings.json", True)
    seen = []
    fake(monkeypatch, run, [turn()], seen)
    root = run.prepare("talk", tmp_path)
    run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    cmd = seen[0]
    assert cmd[cmd.index("--permission-mode") + 1] == "manual"
    assert cmd[cmd.index("--allowedTools") + 1] == "Read,Agent"
    written = Path(cmd[cmd.index("--settings") + 1])
    assert written.parent == root.parent and root not in written.parents
    assert json.loads(written.read_text()) == {"hooks": {"x": "%s/hook.py %s-hook.log" % (folder, root)}}


def test_without_options_a_scenario_runs_as_before(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {})
    seen = []
    fake(monkeypatch, run, [turn()], seen)
    root = run.prepare("talk", tmp_path)
    run.converse("talk", root, tmp_path / "run.log", 60, "m", 1)
    cmd = seen[0]
    assert cmd[cmd.index("--permission-mode") + 1] == "acceptEdits" and "--settings" not in cmd
    assert cmd[cmd.index("--allowedTools") + 1] == run.ALLOWED_TOOLS


def test_denials_a_probe_expects_are_not_an_error(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\nexpect_denials: true\n')
    denied = log(init(session_id="s-1"), result(permission_denials=[{"tool_name": "Bash", "tool_input": {}}]))
    fake(monkeypatch, run, [denied], [])
    root = run.prepare("talk", tmp_path)
    assert run.converse("talk", root, tmp_path / "run.log", 60, "m", 1) == (None, [])
    scenario(tmp_path / "b", monkeypatch, run, {}, yaml='prompt: "go"\n')
    fake(monkeypatch, run, [denied], [])
    root = run.prepare("talk", tmp_path / "b")
    error, _ = run.converse("talk", root, tmp_path / "b" / "run.log", 60, "m", 1)
    assert error and error.startswith("permission denials")


@pytest.mark.parametrize("bad", ["permission_mode: yolo\n", "settings: ../x.json\n", "expect_denials: maybe\n",
                                 "allowed_tools: 3\n"])
def test_malformed_probe_options_are_refused(tmp_path, monkeypatch, bad):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\n' + bad)
    with pytest.raises(SystemExit):
        run.load_scenario("talk")


# observations: what a run did that is not a blocking matter, counted and never a verdict

def test_observations_are_recorded_and_never_change_the_verdict(tmp_path, monkeypatch):
    run = load_run()
    folder = scenario(tmp_path, monkeypatch, run, {})
    (folder / "check.py").write_text(
        "def check(root, log):\n    return []\n\n"
        "def observe(root, log, info):\n    return ['did-not-finish', 'asked-twice']\n", encoding="utf-8")
    fake(monkeypatch, run, [turn()], [])
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    record = {}
    status, reasons = run.run_once("talk", 1, 60, "m", record)
    assert status == "PASS" and reasons == [] and record["observations"] == ["did-not-finish", "asked-twice"]


def test_an_observation_that_is_not_a_plain_label_is_not_recorded(tmp_path, monkeypatch):
    run = load_run()
    folder = scenario(tmp_path, monkeypatch, run, {})
    (folder / "check.py").write_text(
        "def check(root, log):\n    return []\n\n"
        "def observe(root, log):\n    return ['fine-label', 'Not a label: has text from a run']\n", encoding="utf-8")
    fake(monkeypatch, run, [turn()], [])
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    record = {}
    run.run_once("talk", 1, 60, "m", record)
    assert record["observations"] == ["fine-label", "unlabelled"]


def test_the_results_count_observations_and_give_an_upper_bound_on_the_failure_rate(tmp_path, monkeypatch):
    run = load_run()
    records = [{"observations": ["did-not-finish"]}, {"observations": []}, {"observations": ["did-not-finish"]}]
    data = run.results_data("talk", "standard", "m", ["PASS", "PASS", "FAIL"], records, ("c", False), ("c", False),
                            "1.0")
    assert data["observations"] == {"did-not-finish": 2}
    assert data["failure_rate_upper_95"] == pytest.approx(0.8646, abs=1e-3)  # 1 failure in 3 graded runs


@pytest.mark.parametrize("failures, graded, bound", [(0, 3, 0.6316), (0, 10, 0.2589), (0, 30, 0.0950),
                                                     (2, 10, 0.5069), (0, 0, None)])
def test_the_upper_bound_is_the_exact_binomial_one(failures, graded, bound):
    run = load_run()
    found = run.upper_bound_95(failures, graded)
    assert found == (None if bound is None else pytest.approx(bound, abs=1e-3))


def test_a_setup_that_asks_for_it_is_given_the_runs_number(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {"setup.py": "def setup(root, number):\n    (root / 'n.txt').write_text(str(number))\n"})
    assert (run.prepare("talk", tmp_path, 4) / "n.txt").read_text() == "4"


def test_a_scenario_sets_how_many_runs_it_takes_and_the_command_line_overrides_it(tmp_path, monkeypatch):
    run = load_run()
    scenario(tmp_path, monkeypatch, run, {}, yaml='prompt: "go"\nruns: 10\n')
    assert run.load_scenario("talk")["runs"] == 10
    seen = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "run_once", lambda name, i, timeout, model, record: seen.append(i) or ("PASS", []))
    run.main(["--scenario", "talk"])
    assert seen == list(range(1, 11))
    seen.clear()
    run.main(["--scenario", "talk", "--k", "2"])
    assert seen == [1, 2]
