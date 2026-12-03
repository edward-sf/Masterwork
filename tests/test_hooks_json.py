"""Masterwork ships two hooks, the read-only session-start notice and the seatbelt on the two building Roles'
calls, and no approval machinery."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path(__file__).parent.parent / "plugin"
SCRIPTS = PLUGIN / "scripts"
REMOVED_COMMANDS = ("approve-package", "approve-delivery", "resolve-escalation", "amend-package",
                    "abandon-package", "deliver-package", "review-package")


def _hooks():
    return json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]


def _sources():
    return {f.relative_to(SCRIPTS).as_posix(): f.read_text(encoding="utf-8") for f in sorted(SCRIPTS.rglob("*.py"))}


SESSION_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_session.py"'
TOOL_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/hook_tool.py"'


def test_hooks_json_holds_the_session_notice_and_the_role_hook():
    assert _hooks().keys() == {"SessionStart", "PreToolUse"}
    commands = [h["command"] for entry in _hooks()["SessionStart"] for h in entry["hooks"]]
    assert commands == [SESSION_COMMAND]
    assert _hooks()["PreToolUse"] == [{"matcher": "Bash|Edit|Write",
                                       "hooks": [{"type": "command", "command": TOOL_COMMAND, "timeout": 5}]}]


def test_no_approval_machinery_is_left():
    assert [f.name for name in ("approvals.py", "hook_prompt.py", "hook_guard.py")
            for f in SCRIPTS.rglob(name)] == []
    found = [(name, word) for name, text in _sources().items()
             for word in ("approvals", "on_prompt", "on_pre_tool_use") if word in text]
    assert found == []


def test_mw_messages_name_no_removed_command():
    pattern = re.compile(r"/masterwork:(?:%s)" % "|".join(REMOVED_COMMANDS))
    assert [(name, m) for name, text in _sources().items() for m in pattern.findall(text)] == []


def test_the_hook_does_not_fail_closed():
    for entries in _hooks().values():  # a plugin failure (no python3, say) must never brick the session
        for entry in entries:
            assert [h.get("onFailure", "continue") for h in entry["hooks"]] == ["continue"]


def test_hook_command_starts_its_script_from_a_plugin_root_with_a_space(git_repo, tmp_path_factory):
    root = tmp_path_factory.mktemp("install") / "Application Support" / "masterwork plugin"
    shutil.copytree(str(PLUGIN), str(root), ignore=shutil.ignore_patterns("__pycache__"))
    ((command,),) = [[h["command"] for h in entry["hooks"]] for entry in _hooks()["SessionStart"]]
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(root), HOME=str(tmp_path_factory.mktemp("home")),
               PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"])
    p = subprocess.run(["sh", "-c", command], input=json.dumps({"cwd": str(git_repo)}), capture_output=True,
                       text=True, cwd=str(git_repo), env=env)
    assert p.returncode == 0, p.stderr
    assert "/masterwork:onboarding" in p.stdout
    ((command,),) = [[h["command"] for h in entry["hooks"]] for entry in _hooks()["PreToolUse"]]
    for tool_input, refused in (({"command": "git commit -m x"}, True), ({"command": "git status"}, False)):
        event = {"cwd": str(git_repo), "agent_type": "masterwork:engineer", "tool_name": "Bash",
                 "tool_input": tool_input}
        p = subprocess.run(["sh", "-c", command], input=json.dumps(event), capture_output=True, text=True,
                           cwd=str(git_repo), env=env)
        assert (p.returncode, p.stderr) == (0, "")
        assert ('"permissionDecision": "deny"' in p.stdout) is refused
