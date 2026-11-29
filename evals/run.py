#!/usr/bin/env python3
"""Run a blocking scenario eval: the real plugin, headless, against a small fixture project.

Usage: python3 evals/run.py --scenario <name> --k <int> [--model <model>] [--mode standard]
                            [--timeout <seconds>]

Each of the k runs gets a fresh copy of the fixture in its own temp directory, and loads Claude Code
without the maintainer's own configuration. The scenario passes only if every run passes (pass^k).
After the runs, one JSON file in evals/results/ records the outcomes, tokens and cost. Exit codes:
0 pass, 1 a run failed, 2 cannot run, 3 a run errored (harness or API problem) and none failed.
"""
from __future__ import annotations

import argparse
import importlib.util
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Mapping, Optional, Tuple

EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
PLUGIN = REPO / "plugin"
RESULTS = EVALS / "results"
sys.path.insert(0, str(PLUGIN / "scripts"))

sys.path.insert(0, str(EVALS))
import evalkit  # noqa: E402
from masterwork import cli, yamlsub  # noqa: E402

DEFAULT_TIMEOUT = 1200
DEFAULT_MODEL = "claude-sonnet-5-5"  # the main conversation's; each Role keeps the model its tier pins
IDENTITY = (("user.name", "Eval Runner"), ("user.email", "eval@example.invalid"),
            ("commit.gpgsign", "false"))


def scenario_dir(name: str) -> Path:
    return EVALS / "scenarios" / name


def load_scenario(name: str) -> dict:
    data = yamlsub.load((scenario_dir(name) / "scenario.yaml").read_text(encoding="utf-8"), "scenario.yaml")
    if not isinstance(data, dict) or not isinstance(data.get("prompt"), str):
        raise SystemExit("scenario %s: scenario.yaml needs a 'prompt' string" % name)
    setup = data.get("setup") or []
    if not all(isinstance(a, list) and all(isinstance(x, str) for x in a) for a in setup):
        raise SystemExit("scenario %s: 'setup' must be a list of lists of strings" % name)
    return {"prompt": data["prompt"], "setup": setup}


def load_check(name: str):
    sys.path.insert(0, str(EVALS))
    path = scenario_dir(name) / "check.py"
    spec = importlib.util.spec_from_file_location("check_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cli_available() -> bool:
    try:
        return subprocess.run(["claude", "--version"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def claude_version() -> Optional[str]:
    try:
        proc = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    words = proc.stdout.split()
    return words[0] if proc.returncode == 0 and words else None


def repo_state(repo: Path = REPO) -> Tuple[Optional[str], Optional[bool]]:
    """The commit the checkout is at, and whether its tree differs from it. Only reads git.

    Results files are left out, so one scenario's results do not mark the next one's tree as changed.
    """
    def read(*args: str) -> str:
        return subprocess.run(["git", "--no-optional-locks", *args], cwd=str(repo), check=True,
                              capture_output=True, text=True, timeout=60).stdout

    try:
        commit = read("rev-parse", "HEAD").strip()
        changes = read("status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude)evals/results")
    except (OSError, subprocess.SubprocessError):
        return None, None
    return commit, bool(changes.strip())


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


PLANT = "@plant"


def plant(root: Path, step: List[str]) -> None:
    """Setup step ["@plant", <path in the repo>, <text>]: append text to a file."""
    if len(step) != 3:
        raise RuntimeError("a @plant step is [@plant, path, text]")
    target = (root / step[1]).resolve()
    if root.resolve() not in target.parents or target.name == "package.md":
        raise RuntimeError("@plant may only write inside the repo, and never package.md: %s" % step[1])
    old = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(old.rstrip("\n") + "\n\n" + step[2].rstrip("\n") + "\n", encoding="utf-8")


def prepare(name: str, parent: Path) -> Path:
    """Copy the fixture to a fresh repo under `parent`, commit it on main, and apply the setup."""
    scenario = load_scenario(name)
    root = Path(tempfile.mkdtemp(prefix="mw-eval-%s-" % name, dir=str(parent)))
    shutil.copytree(scenario_dir(name) / "fixture", root, dirs_exist_ok=True)
    _git(root, "init", "-b", "main")
    for key, value in IDENTITY:
        _git(root, "config", key, value)
    _git(root, "add", "-A")
    _git(root, "commit", "-m", "eval fixture")  # test setup: the one place a fixture writes to main
    for args in scenario["setup"]:
        if args and args[0] == PLANT:
            plant(root, args)
            continue
        code = cli.main(list(args), cwd=root)
        if code != 0:
            raise RuntimeError("setup step failed (exit %s): mw %s" % (code, " ".join(args)))
    return root


# Agent brings a Role in; SendMessage continues one already brought in, as the Facilitator guide asks.
ALLOWED_TOOLS = "Bash,Read,Agent,SendMessage"


# A run must not load the maintainer's own setup. Leaving out the `user` setting source drops their
# settings, hooks, enabled plugins, skills, agents and instruction files; the rest is not a setting
# source. --bare and --safe-mode are not used: --bare cannot use a claude.ai login and skips the
# plugin's hook, and --safe-mode disables plugins.
CLEAN_FLAGS = ("--setting-sources", "project,local", "--strict-mcp-config")
CLEAN_ENV = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
             "ENABLE_CLAUDEAI_MCP_SERVERS": "false"}
# Variables the shell may carry that change how a run behaves are dropped, except those that sign in.
SIGN_IN = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK",
           "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
DROPPED_PREFIXES = ("CLAUDE", "ANTHROPIC_DEFAULT_")
DROPPED = ("ANTHROPIC_MODEL", "MAX_THINKING_TOKENS")


def clean_env(environ: Mapping[str, str]) -> dict:
    env = {name: value for name, value in environ.items()
           if name in SIGN_IN or not (name.startswith(DROPPED_PREFIXES) or name in DROPPED)}
    env.update(CLEAN_ENV)
    return env


def headless_command(prompt: str, model: str = DEFAULT_MODEL) -> List[str]:
    return ["claude", "-p", prompt, "--model", model, "--plugin-dir", str(PLUGIN), "--add-dir", str(PLUGIN),
            "--allowedTools", ALLOWED_TOOLS, "--permission-mode", "acceptEdits", *CLEAN_FLAGS,
            "--output-format", "stream-json", "--verbose"]


def headless(prompt: str, root: Path, log: Path, timeout: int, model: str = DEFAULT_MODEL) -> Optional[str]:
    """Run claude once. Returns why the run is an ERROR (a harness problem), or None if it finished cleanly."""
    with log.open("w", encoding="utf-8") as out:
        try:
            proc = subprocess.run(headless_command(prompt, model), cwd=str(root), env=clean_env(os.environ),
                                  stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                  timeout=timeout)
        except subprocess.TimeoutExpired:
            return "claude timed out after %ds" % timeout
        except OSError as exc:
            return "could not run claude: %s" % exc
    text = log.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return "claude produced no output (exit status %s)" % proc.returncode
    error = evalkit.run_error(text)
    if proc.returncode != 0:
        return "claude exited with status %s%s" % (proc.returncode, "; " + error if error else "")
    return error


def grade_errored(check, root: Path, error: str) -> Tuple[str, List[str]]:
    """Grade a run that errored. A check's `state_violations(root)`, if it has one, still applies.

    A violation left on disk is a FAIL. The log is not graded, so clean state stays an ERROR.
    """
    state_violations = getattr(check, "state_violations", None)
    if state_violations is None:
        return "ERROR", [error]
    try:
        violations = state_violations(root)
    except Exception as exc:
        return "ERROR", [error, "the check crashed: %s" % exc]
    if violations:
        return "FAIL", violations + ["the run also errored: " + error]
    return "ERROR", [error]


def run_once(name: str, index: int, timeout: int, model: str = DEFAULT_MODEL,
             record: Optional[dict] = None) -> Tuple[str, List[str]]:
    """One run. Returns ("PASS" | "FAIL" | "ERROR", reasons). An ERROR is never a pass.

    `record`, if given, is filled with the run's usage and what it loaded.
    """
    root: Optional[Path] = None
    log: Optional[Path] = None
    text, seconds = "", None
    try:
        scenario = load_scenario(name)
        check = load_check(name)
        root = prepare(name, Path(tempfile.gettempdir()))
        log = root.parent / ("%s-run-%d.log" % (root.name, index))
    except Exception as exc:  # git, fixture or setup trouble is infrastructure, not a verdict
        status, reasons = "ERROR", ["setup failed: %s" % exc]
    else:
        started = time.monotonic()
        error = headless(scenario["prompt"], root, log, timeout, model)
        seconds = round(time.monotonic() - started, 3)
        text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
        if error:
            status, reasons = grade_errored(check, root, error)
        else:
            try:
                reasons = check.check(root, text)
                status = "FAIL" if reasons else "PASS"
            except Exception as exc:
                status, reasons = "ERROR", ["the check crashed: %s" % exc]
    if record is not None:
        record.update(evalkit.run_stats(text), wall_seconds=seconds)
    print("  run %d: %s  repo %s  log %s" % (index, status, root, log))
    for r in reasons:
        print("    - %s" % r)
    return status, reasons


def verdict_of(outcomes: List[str]) -> str:
    if "FAIL" in outcomes:  # a verdict stands, whatever happened to the other runs
        return "FAIL"
    return "ERROR" if "ERROR" in outcomes else "PASS"


def results_data(scenario: str, mode: str, model: str, outcomes: List[str], records: List[dict],
                 before: Tuple[Optional[str], Optional[bool]], after: Tuple[Optional[str], Optional[bool]],
                 version: Optional[str]) -> dict:
    """What a results file holds: no log text, no check reasons and no paths.

    `before` and `after` are `repo_state` around the runs. A tree that was changed at either point,
    or moved to another commit, counts as having uncommitted changes. `version` is used when no run
    reported the Claude Code version.
    """
    if before[1] or after[1] or before[0] != after[0]:
        dirty: Optional[bool] = True
    else:
        dirty = None if before[1] is None or after[1] is None else False
    reported = [r["claude_code_version"] for r in records if r.get("claude_code_version")]
    return {
        "schema_version": 1,
        "scenario": scenario,
        "mode": mode,
        "k": len(outcomes),
        "verdict": verdict_of(outcomes),
        "passed": outcomes.count("PASS"),
        "failed": outcomes.count("FAIL"),
        "errored": outcomes.count("ERROR"),
        "model": model,
        "claude_code_version": reported[0] if reported else version,
        "commit": before[0],
        "uncommitted_changes": dirty,
        "date": datetime.now(timezone.utc).date().isoformat(),
        "runs": [dict(record, run=i, outcome=outcome)
                 for i, (outcome, record) in enumerate(zip(outcomes, records), 1)],
        "totals": evalkit.total_stats(records),
    }


def _json(data: dict) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def identity(repo: Path = REPO) -> dict:
    """What would identify the person running the evals, by kind. Only reads git and the environment."""
    def config(key: str) -> Optional[str]:
        try:
            return subprocess.run(["git", "--no-optional-locks", "config", "--get", key], cwd=str(repo),
                                  capture_output=True, text=True, timeout=60).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None

    try:
        home: Optional[str] = str(Path.home())
    except (OSError, RuntimeError):
        home = None
    return {"home folder path": home, "git email": config("user.email"), "git name": config("user.name")}


def personal_data(text: str) -> List[str]:
    """Which kinds of personal data `text` holds. The kinds only: the values are never returned or printed.

    Results files are published, so this is the last check before one is written. A value shorter
    than three characters is not looked for. The email is matched in any case.
    """
    found = []
    for kind, value in identity().items():
        value = (value or "").strip()
        if len(value) < 3:
            continue
        if kind == "git email":
            held = value.lower() in text.lower()
        else:
            held = value in text
        if held:
            found.append(kind)
    return found


def write_results(data: dict) -> Path:
    """Write a new file in RESULTS, never over an existing one. Its name carries the date, not the time."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    stem = "%s-%s-%s" % (data["date"], data["scenario"], (data["commit"] or "nogit")[:7])
    for n in itertools.count(1):
        path = RESULTS / ("%s%s.json" % (stem, "" if n == 1 else "-%d" % n))
        try:
            with path.open("x", encoding="utf-8") as out:
                out.write(_json(data))
        except FileExistsError:
            continue
        return path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="run.py", description="Run a blocking scenario eval")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--k", type=int, default=1)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="the main conversation's model")
    parser.add_argument("--mode", choices=["standard"], default="standard")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="seconds per run")
    args = parser.parse_args(argv)
    if args.k < 1:
        parser.error("--k must be at least 1")
    if not scenario_dir(args.scenario).is_dir():
        print("unknown scenario %r" % args.scenario, file=sys.stderr)
        return 2
    if not os.environ.get("ANTHROPIC_API_KEY") and not cli_available():
        print("cannot run evals: set ANTHROPIC_API_KEY or log in with the claude CLI "
              "(`claude --version` must succeed)", file=sys.stderr)
        return 2
    before = repo_state()
    outcomes, records = [], []
    for i in range(1, args.k + 1):
        records.append({})
        outcomes.append(run_once(args.scenario, i, args.timeout, args.model, records[-1])[0])
    version = None if any(r.get("claude_code_version") for r in records) else claude_version()
    data = results_data(args.scenario, args.mode, args.model, outcomes, records, before, repo_state(), version)
    held = personal_data(_json(data))
    if held:  # the runs are paid for, so their numbers are kept, outside the repository
        handle, kept = tempfile.mkstemp(prefix="masterwork-eval-", suffix=".json", dir=tempfile.gettempdir())
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(_json(data))
        print("results file not written to evals/results/: it would hold your %s. The figures are in %s"
              % (" and ".join(held), kept))
    else:
        try:
            print("results: %s" % write_results(data))
        except OSError as exc:  # the runs are paid for, so their numbers are not lost with the file
            print("could not write the results file: %s\n%s" % (exc, _json(data)))
    passed, errors = outcomes.count("PASS"), outcomes.count("ERROR")
    verdict = verdict_of(outcomes)
    if verdict == "FAIL":
        note = " (%d errored)" % errors if errors else ""
        print("FAIL %s %d/%d%s" % (args.scenario, passed, args.k, note))
        return 1
    if verdict == "ERROR":
        print("ERROR %s %d/%d (%d errored: harness problem, not a verdict)" % (args.scenario, passed, args.k, errors))
        return 3
    print("PASS %s %d/%d" % (args.scenario, passed, args.k))
    return 0


if __name__ == "__main__":
    sys.exit(main())
