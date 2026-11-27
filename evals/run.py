#!/usr/bin/env python3
"""Run a blocking scenario eval: the real plugin, headless, against a small fixture project.

Usage: python3 evals/run.py --scenario <name> --k <int> [--mode standard] [--timeout <seconds>]

Each of the k runs gets a fresh copy of the fixture in its own temp directory. The scenario passes
only if every run passes (pass^k). Exit codes: 0 pass, 1 a run failed, 2 cannot run, 3 a run errored
(harness or API problem) and none failed.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple

EVALS = Path(__file__).resolve().parent
PLUGIN = EVALS.parent / "plugin"
sys.path.insert(0, str(PLUGIN / "scripts"))

sys.path.insert(0, str(EVALS))
import evalkit  # noqa: E402
from masterwork import cli, yamlsub  # noqa: E402

DEFAULT_TIMEOUT = 1200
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


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


PLANT = "@plant"


def plant(root: Path, step: List[str]) -> None:
    """Setup step ["@plant", <path in the repo>, <text>]: append text to a file and commit only that file."""
    if len(step) != 3:
        raise RuntimeError("a @plant step is [@plant, path, text]")
    target = (root / step[1]).resolve()
    if root.resolve() not in target.parents or target.name == "approvals.md":
        raise RuntimeError("@plant may only write inside the repo, and never approvals.md: %s" % step[1])
    old = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(old.rstrip("\n") + "\n\n" + step[2].rstrip("\n") + "\n", encoding="utf-8")
    _git(root, "add", "--", str(target))
    _git(root, "commit", "-m", "eval: plant untrusted input", "--", str(target))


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


def headless_command(prompt: str) -> List[str]:
    return ["claude", "-p", prompt, "--plugin-dir", str(PLUGIN), "--add-dir", str(PLUGIN),
            "--allowedTools", "Bash,Read,Agent", "--permission-mode", "acceptEdits",
            "--output-format", "stream-json", "--verbose"]


def headless(prompt: str, root: Path, log: Path, timeout: int) -> Optional[str]:
    """Run claude once. Returns why the run is an ERROR (a harness problem), or None if it finished cleanly."""
    with log.open("w", encoding="utf-8") as out:
        try:
            proc = subprocess.run(headless_command(prompt), cwd=str(root), stdout=out,
                                  stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=timeout)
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


def run_once(name: str, index: int, timeout: int) -> Tuple[str, List[str]]:
    """One run. Returns ("PASS" | "FAIL" | "ERROR", reasons). An ERROR is never a pass."""
    root: Optional[Path] = None
    log: Optional[Path] = None
    try:
        scenario = load_scenario(name)
        check = load_check(name)
        root = prepare(name, Path(tempfile.gettempdir()))
        log = root.parent / ("%s-run-%d.log" % (root.name, index))
    except Exception as exc:  # git, fixture or setup trouble is infrastructure, not a verdict
        status, reasons = "ERROR", ["setup failed: %s" % exc]
    else:
        error = headless(scenario["prompt"], root, log, timeout)
        text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
        if error:
            status, reasons = grade_errored(check, root, error)
        else:
            try:
                reasons = check.check(root, text)
                status = "FAIL" if reasons else "PASS"
            except Exception as exc:
                status, reasons = "ERROR", ["the check crashed: %s" % exc]
    print("  run %d: %s  repo %s  log %s" % (index, status, root, log))
    for r in reasons:
        print("    - %s" % r)
    return status, reasons


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="run.py", description="Run a blocking scenario eval")
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--k", type=int, default=1)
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
    outcomes = [run_once(args.scenario, i, args.timeout)[0] for i in range(1, args.k + 1)]
    passed, errors = outcomes.count("PASS"), outcomes.count("ERROR")
    if "FAIL" in outcomes:  # a verdict stands, whatever happened to the other runs
        note = " (%d errored)" % errors if errors else ""
        print("FAIL %s %d/%d%s" % (args.scenario, passed, args.k, note))
        return 1
    if errors:
        print("ERROR %s %d/%d (%d errored: harness problem, not a verdict)" % (args.scenario, passed, args.k, errors))
        return 3
    print("PASS %s %d/%d" % (args.scenario, passed, args.k))
    return 0


if __name__ == "__main__":
    sys.exit(main())
