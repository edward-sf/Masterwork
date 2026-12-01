"""What the eval runner records: the model, usage and cost, a clean configuration and a results file.

The events below have the shape of real ones from Claude Code 2.1.332, with made-up numbers. No model
is called.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import git

EVALS = Path(__file__).resolve().parent.parent / "evals"
sys.path.insert(0, str(EVALS))

import evalkit  # noqa: E402

SECRET = "TEXT-FROM-THE-CONVERSATION"


def load_run():
    spec = importlib.util.spec_from_file_location("evals_run", EVALS / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def init(**over):
    event = {"type": "system", "subtype": "init", "model": "claude-sonnet-5-5", "claude_code_version": "2.1.332",
             "cwd": "/private/" + SECRET, "mcp_servers": [],
             "plugins": [{"name": "masterwork", "source": "masterwork@inline", "path": "/p/" + SECRET},
                         {"name": "built", "source": "built@builtin", "path": "built"}]}
    event.update(over)
    return event


def model_usage(input_, output, read, created, cost):
    return {"inputTokens": input_, "outputTokens": output, "cacheReadInputTokens": read,
            "cacheCreationInputTokens": created, "costUSD": cost, "webSearchRequests": 0, "contextWindow": 1000000}


def result(turns=3, duration=1500, cost=0.75, models=None, **over):
    event = {"type": "result", "subtype": "success", "is_error": False, "permission_denials": [],
             "num_turns": turns, "duration_ms": duration, "duration_api_ms": 900, "total_cost_usd": cost,
             # the main conversation only, so it undercounts and is not recorded
             "usage": {"input_tokens": 1, "output_tokens": 2, "cache_read_input_tokens": 3,
                       "cache_creation_input_tokens": 4},
             "modelUsage": models if models is not None else {
                 "claude-sonnet-5-5": model_usage(10, 20, 300, 40, 0.25),
                 "claude-opus-5-5": model_usage(1, 2, 30, 4, 0.5)},
             "result": SECRET}
    event.update(over)
    return event


def log(*events):
    return "\n".join(json.dumps(e) for e in events)


# reading the events

def test_run_stats_reads_cost_tokens_turns_and_the_split_per_model():
    stats = evalkit.run_stats(log(init(), result()))
    assert stats["cost_usd"] == 0.75
    assert stats["tokens"] == {"input": 11, "output": 22, "cache_read": 330, "cache_creation": 44, "total": 407}
    assert stats["models"]["claude-opus-5-5"] == {"input": 1, "output": 2, "cache_read": 30, "cache_creation": 4,
                                                  "total": 37, "cost_usd": 0.5}
    assert (stats["turns"], stats["duration_ms"]) == (3, 1500)
    assert stats["main_model"] == "claude-sonnet-5-5" and stats["claude_code_version"] == "2.1.332"
    assert stats["loaded"] == {"plugins": ["masterwork@inline", "built@builtin"], "other_plugins": 0,
                               "mcp_servers": 0}
    assert SECRET not in json.dumps(stats)


def test_run_stats_counts_what_it_cannot_name_safely():
    """A plugin or MCP server from the maintainer's own setup is counted. Its name stays in the local log."""
    private = [{"name": "masterwork", "source": "masterwork@inline"},
               {"name": "tool", "source": "tool@" + SECRET},
               {"name": "odd", "source": "/home/" + SECRET + "/plugin@builtin"},
               {"name": SECRET},
               {"name": "shaped", "source": {"url": SECRET}}]
    stats = evalkit.run_stats(log(init(plugins=private, mcp_servers=[{"name": SECRET, "status": "connected"}]),
                                  result()))
    assert stats["loaded"] == {"plugins": ["masterwork@inline"], "other_plugins": 4, "mcp_servers": 1}
    assert SECRET not in json.dumps(stats)


def test_run_stats_takes_running_totals_from_the_last_result_and_adds_up_turns():
    # a background subagent that finishes after a turn ends starts another turn, with its own result
    first = result(turns=4, duration=1000, cost=0.25, models={"m": model_usage(1, 1, 1, 1, 0.25)})
    last = result(turns=2, duration=500, cost=0.75, models={"m": model_usage(5, 5, 5, 5, 0.75)})
    stats = evalkit.run_stats(log(init(), first, init(model="other"), last))
    assert stats["cost_usd"] == 0.75 and stats["tokens"]["total"] == 20
    assert (stats["turns"], stats["duration_ms"]) == (6, 1500)
    assert stats["result_events"] == [{"num_turns": 4, "duration_ms": 1000, "total_cost_usd": 0.25},
                                      {"num_turns": 2, "duration_ms": 500, "total_cost_usd": 0.75}]
    assert stats["main_model"] == "claude-sonnet-5-5"


@pytest.mark.parametrize("text", ["", "not json", log(init())])
def test_run_stats_without_a_result_event_records_nothing_as_zero(text):
    stats = evalkit.run_stats(text)
    assert [stats[k] for k in ("cost_usd", "tokens", "turns", "duration_ms")] == [None] * 4
    assert stats["models"] == {} and stats["result_events"] == []


@pytest.mark.parametrize("models", [{}, "junk", {"m": "junk"}, {"m": {"inputTokens": 1}},
                                    {"m": dict(model_usage(1, 1, 1, 1, 1), outputTokens="9")}])
def test_run_stats_never_publishes_a_partial_token_count(models):
    stats = evalkit.run_stats(log(result(models=models)))
    assert stats["tokens"] is None and stats["models"] == {}
    assert stats["cost_usd"] == 0.75
    assert stats["loaded"] is None and stats["main_model"] is None


def test_total_stats_adds_runs_and_counts_the_ones_with_no_usage():
    one = evalkit.run_stats(log(init(), result()))
    one["wall_seconds"] = 2.5
    none = evalkit.run_stats("")
    none["wall_seconds"] = 1.0
    total = evalkit.total_stats([one, one, none])
    assert total["cost_usd"] == 1.5 and total["tokens"]["total"] == 814
    assert total["models"]["claude-opus-5-5"]["total"] == 74 and total["models"]["claude-opus-5-5"]["cost_usd"] == 1.0
    assert (total["turns"], total["duration_ms"], total["wall_seconds"]) == (6, 3000, 6.0)
    assert total["runs_without_usage"] == 1
    empty = evalkit.total_stats([none])
    assert (empty["cost_usd"], empty["tokens"], empty["turns"], empty["runs_without_usage"]) == (None, None, None, 1)


# the model and the clean configuration

def test_the_headless_command_names_the_model_and_leaves_the_maintainers_setup_out():
    run = load_run()
    cmd = run.headless_command("p")
    assert cmd[cmd.index("--model") + 1] == "claude-sonnet-5-5"
    assert cmd[cmd.index("--setting-sources") + 1] == "project,local"
    assert "--strict-mcp-config" in cmd and "--plugin-dir" in cmd
    # either of these would also drop the plugin's own hook, and --bare cannot use a claude.ai login
    assert "--bare" not in cmd and "--safe-mode" not in cmd
    other = run.headless_command("p", "claude-opus-5-5")
    assert other[other.index("--model") + 1] == "claude-opus-5-5"


def test_clean_env_drops_inherited_settings_and_keeps_the_sign_in():
    run = load_run()
    kept = {"PATH": "/bin", "HOME": "/h", "ANTHROPIC_API_KEY": "k", "ANTHROPIC_BASE_URL": "u",
            "CLAUDE_CONFIG_DIR": "/c", "CLAUDE_CODE_OAUTH_TOKEN": "t", "CLAUDE_CODE_USE_BEDROCK": "1",
            "CLAUDE_CODE_USE_VERTEX": "1", "CLAUDE_CODE_USE_FOUNDRY": "1"}
    dropped = ["CLAUDECODE", "CLAUDE_EFFORT", "CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_SAFE_MODE",
               "CLAUDE_CODE_SUBAGENT_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE", "CLAUDE_CODE_SESSION_ID",
               "ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
               "MAX_THINKING_TOKENS"]
    env = run.clean_env(dict(kept, **{name: "x" for name in dropped}))
    assert env == dict(kept, CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", CLAUDE_CODE_DISABLE_CLAUDE_MDS="1",
                       ENABLE_CLAUDEAI_MCP_SERVERS="false")


def fake_claude(monkeypatch, run, text, seen):
    real = subprocess.run

    def fake(cmd, **kwargs):
        if cmd[0] != "claude":
            return real(cmd, **kwargs)
        if cmd[1] == "--version":
            return subprocess.CompletedProcess(cmd, 0, stdout="9.9.9 (Claude Code)\n")
        seen.append((cmd, kwargs))
        kwargs["stdout"].write(text)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(run.subprocess, "run", fake)


def test_headless_runs_with_the_chosen_model_and_the_clean_environment(monkeypatch, tmp_path):
    run = load_run()
    seen = []
    fake_claude(monkeypatch, run, log(init(), result()), seen)
    monkeypatch.setenv("CLAUDE_CODE_SUBAGENT_MODEL", "haiku")
    assert run.headless("p", tmp_path, tmp_path / "log", 5, "some-model") is None
    cmd, kwargs = seen[0]
    assert cmd[cmd.index("--model") + 1] == "some-model"
    assert "CLAUDE_CODE_SUBAGENT_MODEL" not in kwargs["env"]
    assert kwargs["env"]["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] == "1"


# the commit the results belong to

def test_repo_state_reads_the_commit_and_ignores_earlier_results(git_repo):
    run = load_run()
    head = git(git_repo, "rev-parse", "HEAD").strip()
    assert run.repo_state(git_repo) == (head, False)
    results = git_repo / "evals" / "results"
    results.mkdir(parents=True)
    (results / "earlier.json").write_text("{}\n")
    assert run.repo_state(git_repo) == (head, False)
    (git_repo / "evals" / "other.py").write_text("x = 1\n")
    assert run.repo_state(git_repo) == (head, True)


def test_repo_state_outside_a_repository_is_unknown(tmp_path):
    assert load_run().repo_state(tmp_path) == (None, None)


# the results file

def scenario_run(monkeypatch, tmp_path, texts, extra=()):
    """run.main with claude faked to write each of `texts` in turn. Returns (exit code, the results file)."""
    run = load_run()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(run, "load_check", lambda name: type("Check", (), {"check": staticmethod(
        lambda root, text: [SECRET] if "bad" in text else [])}))
    queue = iter(texts)
    real = subprocess.run

    def fake(cmd, **kwargs):
        if cmd[0] != "claude":
            return real(cmd, **kwargs)
        kwargs["stdout"].write(next(queue))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(run.subprocess, "run", fake)
    code = run.main(["--scenario", "screening-on-create", "--k", str(len(texts)), *extra])
    files = list((tmp_path / "results").glob("*.json"))
    assert len(files) == 1
    return code, files[0]


def test_a_scenario_writes_one_results_file_a_scorecard_can_cite(monkeypatch, tmp_path, capsys):
    bad = log(init(), result(note="bad"))
    errored = log(init(), result(is_error=True, subtype="error_during_execution"))
    code, path = scenario_run(monkeypatch, tmp_path, [log(init(), result()), bad, errored])
    assert code == 1
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    assert (data["schema_version"], data["scenario"], data["mode"], data["k"]) == (1, "screening-on-create",
                                                                                  "standard", 3)
    assert (data["verdict"], data["passed"], data["failed"], data["errored"]) == ("FAIL", 1, 1, 1)
    assert data["model"] == "claude-sonnet-5-5" and data["claude_code_version"] == "2.1.332"
    run = load_run()
    commit, _ = run.repo_state()
    assert data["commit"] == commit and data["uncommitted_changes"] in (True, False)
    assert len(data["date"]) == 10 and data["date"][4] == "-"
    assert [r["outcome"] for r in data["runs"]] == ["PASS", "FAIL", "ERROR"]
    assert [r["run"] for r in data["runs"]] == [1, 2, 3]
    assert data["runs"][0]["cost_usd"] == 0.75 and data["runs"][0]["wall_seconds"] >= 0
    assert data["totals"]["cost_usd"] == 2.25 and data["totals"]["tokens"]["total"] == 1221
    assert path.name == "%s-screening-on-create-%s.json" % (data["date"], commit[:7])
    # no log text, no reasons, no paths
    assert SECRET not in text and str(tmp_path) not in text
    out = capsys.readouterr().out.strip().splitlines()
    assert out[-1] == "FAIL screening-on-create 1/3 (1 errored)" and str(path) in out[-2]


def test_the_results_file_records_the_model_asked_for(monkeypatch, tmp_path):
    code, path = scenario_run(monkeypatch, tmp_path, [log(init(), result())], ["--model", "claude-opus-5-5"])
    assert code == 0
    assert json.loads(path.read_text())["model"] == "claude-opus-5-5"


@pytest.mark.parametrize("before, after, dirty", [
    (("a" * 40, False), ("a" * 40, False), False),
    (("a" * 40, False), ("a" * 40, True), True),
    (("a" * 40, False), ("b" * 40, False), True),
    ((None, None), (None, None), None),
])
def test_a_tree_that_changed_during_the_runs_is_not_called_clean(before, after, dirty):
    data = load_run().results_data("s", "standard", "m", ["PASS"], [{}], before, after, None)
    assert data["commit"] == before[0] and data["uncommitted_changes"] is dirty


def test_results_files_never_overwrite_each_other(monkeypatch, tmp_path):
    run = load_run()
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    data = {"scenario": "s", "commit": "a" * 40, "date": "2026-01-01"}
    first, second = run.write_results(data), run.write_results(data)
    assert first != second and first.is_file() and second.is_file()
    assert (first.name, second.name) == ("2026-01-01-s-aaaaaaa.json", "2026-01-01-s-aaaaaaa-2.json")


# the last check before a results file is written

def test_personal_data_names_the_kind_and_never_the_value(monkeypatch, tmp_path):
    run = load_run()
    monkeypatch.setattr(run, "identity", lambda: {"home folder path": "/Users/someone",
                                                  "git email": "Some.One@example.com", "git name": "Some One"})
    assert run.personal_data('{"model": "claude-sonnet-5-5"}') == []
    assert run.personal_data('{"a": "/Users/someone/plugins/x"}') == ["home folder path"]
    assert run.personal_data('{"a": "x@some.one@EXAMPLE.com", "b": "by Some One"}') == ["git email", "git name"]
    # nothing known about the maintainer means nothing to look for
    monkeypatch.setattr(run, "identity", lambda: {"home folder path": "", "git email": None, "git name": "ab"})
    assert run.personal_data('{"a": "ab"}') == []


def test_a_results_file_holding_personal_data_is_kept_out_of_the_repository(monkeypatch, tmp_path, capsys):
    run = load_run()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run.tempfile, "gettempdir", lambda: str(tmp_path))
    monkeypatch.setattr(run, "claude_version", lambda: None)
    monkeypatch.setattr(run, "identity", lambda: {"git email": "claude-opus-5-5"})

    def one(name, index, timeout, model, record):
        record.update(main_model="claude-opus-5-5")
        return "PASS", []

    monkeypatch.setattr(run, "run_once", one)
    assert run.main(["--scenario", "screening-on-create"]) == 0
    out = capsys.readouterr().out
    assert "git email" in out and "claude-opus-5-5" not in out
    assert not (tmp_path / "results").exists()
    kept = list(tmp_path.glob("masterwork-eval-*.json"))
    assert len(kept) == 1 and '"verdict": "PASS"' in kept[0].read_text(encoding="utf-8")


def test_a_results_file_that_cannot_be_written_keeps_the_verdict_and_prints_the_numbers(monkeypatch, tmp_path,
                                                                                       capsys):
    run = load_run()
    blocked = tmp_path / "results"
    blocked.write_text("a file where the folder should be\n")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(run, "RESULTS", blocked)
    monkeypatch.setattr(run, "claude_version", lambda: None)
    monkeypatch.setattr(run, "run_once", lambda *args: ("PASS", []))
    assert run.main(["--scenario", "screening-on-create"]) == 0
    out = capsys.readouterr().out
    assert "could not write the results file" in out and '"verdict": "PASS"' in out


def test_claude_version_comes_from_the_cli_when_no_run_reports_one(monkeypatch):
    run = load_run()
    fake_claude(monkeypatch, run, "", [])
    assert run.claude_version() == "9.9.9"
