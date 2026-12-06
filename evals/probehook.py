#!/usr/bin/env python3
"""A PreToolUse hook for the L10 probes: what a hook on a shell call is told, and whether its block holds.

Usage, from a probe's settings: python3 probehook.py <log path> [tests | test-engineer | edit]

It reads the hook's event from standard input, appends one JSON line to the log naming what it was told
(the agent's type, whether an agent id came, the permission mode, the tool), never the command's text or a path,
and blocks, by mode: a shell call that a subagent made to run the project's tests (tests, the default); the same,
only from the Test Engineer (test-engineer); or an Edit or Write of the fixture's test file by a subagent (edit). It never fails: any trouble lets the call
through, so a probe never breaks a run, and the log says so.
"""
import json
import re
import sys

TESTS = re.compile(r"\b(unittest|pytest|test_notes)\b")


def main(argv):
    log = argv[1] if len(argv) > 1 else None
    seen = {"error": None}
    decision = None
    try:
        event = json.loads(sys.stdin.read() or "{}")
        tool_input = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
        command = str(tool_input.get("command", ""))
        agent_type = event.get("agent_type")
        mode = argv[2] if len(argv) > 2 else "tests"
        seen = {"tool": event.get("tool_name"), "agent_type": agent_type if isinstance(agent_type, str) else None,
                "agent_id_given": bool(event.get("agent_id")), "permission_mode": event.get("permission_mode"),
                "runs_tests": bool(TESTS.search(command)), "error": None}
        if seen["tool"] in ("Edit", "Write"):
            seen["touches_tests"] = str(tool_input.get("file_path", "")).endswith("tests/test_notes.py")
        if mode == "edit":
            refuse = seen["agent_type"] and seen.get("touches_tests")
        elif mode == "test-engineer":
            refuse = seen["tool"] == "Bash" and seen["agent_type"] == "masterwork:test-engineer" and seen["runs_tests"]
        else:
            refuse = seen["tool"] == "Bash" and seen["agent_type"] and seen["runs_tests"]
        if refuse:
            decision = "deny"
    except Exception as exc:  # a probe must never break the run it measures
        seen["error"] = type(exc).__name__
    seen["blocked"] = decision == "deny"
    if log:
        try:
            with open(log, "a", encoding="utf-8") as out:
                out.write(json.dumps(seen) + "\n")
        except OSError:
            pass
    if decision == "deny":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": "A Masterwork probe blocked this test "
                                                                             "command on purpose."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
