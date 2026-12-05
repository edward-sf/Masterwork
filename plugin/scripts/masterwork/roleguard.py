"""The seatbelt on the two building Roles' calls: a PreToolUse hook on Bash, Edit and Write.

It acts only when the call comes from the Engineer or the Test Engineer, by the exact agent name Claude Code gives
it, and only refuses: an Edit or Write outside the project, in git's folder, or to `.claude/` or `.mcp.json`; a shell
command that runs git with anything but status, diff, log, ls-files or rev-parse; a shell command that runs `mw`. Every other call passes
with no output, its input unread when another agent made it.

It runs on every such call in every session with the plugin on, so it imports only json, os and sys, opens no file,
starts nothing, writes nothing and keeps nothing. Its only output is one fixed deny answer, never allow or ask, and
any failure lets the call through silently. It is a seatbelt against plain mistakes and plain steering, never a
limit: `sh -c`, a script file or a one-liner gets round the shell rule.
"""
from __future__ import annotations

import json
import os
import sys

ROLES = frozenset({"masterwork:engineer", "masterwork:test-engineer"})
# The agent settings files the hook guards: the part of changes.WATCHED that can add permissions, hooks or tool
# servers. Copies, held equal to `changes` by a test, so that a call does not load the rest of `mw`.
SETTINGS = (".claude", ".mcp.json")
SETTINGS_SKIPPED = (".claude/worktrees",)
GIT_READS = frozenset({"status", "diff", "log", "ls-files", "rev-parse"})  # the Roles' own "git only to read" list
GIT_OPTIONS_WITH_A_VALUE = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"})
# Words skipped before a command's own word, with any word that starts with "-" or holds "=".
KEYWORDS = frozenset({"if", "then", "elif", "else", "do", "while", "until", "!", "time", "{", "}"})
WRAPPERS = frozenset({"sudo", "env", "command", "builtin", "exec", "nohup", "nice"})
ENDS = frozenset(";&|\n()")

REASONS = {
    "outside": "Masterwork refused this file write: the file is outside the project. Stop, change nothing else, "
               "and return blocked.",
    "guarded": "Masterwork refused this file write: the file is in git's own folder or is an agent settings file "
               "(.claude or .mcp.json). Stop, change nothing else, and return blocked.",
    "git": "Masterwork refused this command: it runs git with something other than status, diff, log, ls-files or "
           "rev-parse. Stop, run nothing else, and return blocked.",
    "mw": "Masterwork refused this command: it runs mw, which only the Facilitator runs. Stop, run nothing else, "
          "and return blocked.",
}


def answer(rule: str) -> dict:
    """The one answer the hook can give, built from constants only."""
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": REASONS[rule]}}


def decide(event: dict):
    """The rule a call breaks, or None. The agent name is read first, and alone for anyone but the two Roles."""
    agent = event.get("agent_type")
    if not isinstance(agent, str) or agent not in ROLES:
        return None
    tool, tool_input = event.get("tool_name"), event.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    if tool == "Bash":
        command = tool_input.get("command")
        return _shell_rule(command) if isinstance(command, str) else None
    if tool in ("Edit", "Write"):
        path, cwd = tool_input.get("file_path"), event.get("cwd")
        return _path_rule(path, cwd) if isinstance(path, str) and isinstance(cwd, str) else None
    return None


def main() -> int:
    """Read the event from standard input, print the answer or nothing, and always return 0."""
    try:
        event = json.loads(sys.stdin.read())
        rule = decide(event) if isinstance(event, dict) else None
        if rule is not None:
            print(json.dumps(answer(rule)))
    except Exception:  # a hook must never break the session: the call goes ahead
        pass
    return 0


# Files


def root(cwd: str) -> str:
    """The top of the project, found without git, as `project.find_root` finds it: the nearest folder holding an
    entry named .git; else the nearest holding .masterwork/ (not the home folder) or masterwork/config.yaml; else
    the working folder."""
    folders = [cwd]
    while os.path.dirname(folders[-1]) != folders[-1]:
        folders.append(os.path.dirname(folders[-1]))
    for folder in folders:
        if os.path.lexists(os.path.join(folder, ".git")):
            return folder
    home = os.path.realpath(os.path.expanduser("~"))
    for folder in folders:
        if os.path.isfile(os.path.join(folder, "masterwork", "config.yaml")) or (
                os.path.isdir(os.path.join(folder, ".masterwork")) and os.path.realpath(folder) != home):
            return folder
    return cwd


def _inside(path: str, top: str):
    """The path relative to `top`, or None when it is not inside it."""
    if path == top:
        return ""
    prefix = top if top.endswith(os.sep) else top + os.sep
    return path[len(prefix):] if path.startswith(prefix) else None


def _within(path: str, items) -> bool:
    return any(path == item or path.startswith(item + "/") for item in items)


def _guarded(rel: str) -> bool:
    """Whether a path inside the project is in git's folder or is a guarded settings file, ignoring case."""
    parts = rel.lower().split(os.sep)
    if ".git" in parts:
        return True
    rel = "/".join(parts)
    return _within(rel, SETTINGS) and not _within(rel, SETTINGS_SKIPPED)


def _path_rule(path: str, cwd: str):
    """Outside is judged where the write lands, with links followed; git's folder and the settings files both as
    written and with links followed."""
    if not os.path.isabs(cwd):
        return None
    cwd = os.path.normpath(cwd)
    top = root(cwd)
    written = os.path.normpath(os.path.join(cwd, path))
    landed = _inside(os.path.realpath(written), os.path.realpath(top))
    if landed is None:
        return "outside"
    as_written = _inside(written, top)
    if _guarded(landed) or (as_written is not None and _guarded(as_written)):
        return "guarded"
    return None


# Shell lines


def _segments(command: str):
    """The words of each simple command in a shell line, in one pass. A command ends at ; & | a newline ( or )
    outside quotes, and a substitution, $( or a backtick, starts one of its own, even inside double quotes. Quotes
    and backslashes are removed as the shell would. A brace is a word like any other."""
    segments, words, word = [], [], []
    started, quote, i, n = False, "", 0, len(command)
    while i < n:
        c = command[i]
        if quote == "'":
            if c == "'":
                quote = ""
            else:
                word.append(c)
            i += 1
            continue
        if c == "\\":
            if i + 1 < n and command[i + 1] != "\n":
                word.append(command[i + 1])
                started = True
            i += 2
            continue
        substitution = c == "`" or (c == "$" and i + 1 < n and command[i + 1] == "(")
        ends = substitution or (not quote and (c in ENDS or c in " \t"))
        if ends:
            if started:
                words.append("".join(word))
            word, started = [], False
            if substitution or c in ENDS:
                if words:
                    segments.append(words)
                words, quote = [], ""
            i += 2 if c == "$" else 1
            continue
        if quote == '"':
            if c == '"':
                quote = ""
            else:
                word.append(c)
        elif c in "'\"":
            quote, started = c, True
        else:
            word.append(c)
            started = True
        i += 1
    if started:
        words.append("".join(word))
    if words:
        segments.append(words)
    return segments


def _git_writes(args) -> bool:
    """Whether git's arguments name anything but status, diff, log or no subcommand. Options before the
    subcommand are skipped, with their value where they take one."""
    i = 0
    while i < len(args):
        if args[i] in GIT_OPTIONS_WITH_A_VALUE:
            i += 2
        elif args[i].startswith("-"):
            i += 1
        else:
            return args[i] not in GIT_READS
    return False


def _shell_rule(command: str):
    for words in _segments(command):
        at = next((i for i, w in enumerate(words)
                   if not (w in KEYWORDS or w in WRAPPERS or w.startswith("-") or "=" in w)), None)
        if at is None:
            continue
        name, rest = words[at].rsplit("/", 1)[-1], words[at + 1:]
        if name == "git" and _git_writes(rest):
            return "git"
        if name in ("mw", "mw.py") or (name.startswith("python") and
                                       any(w == "mw.py" or w.endswith("/mw.py") for w in rest)):
            return "mw"
    return None
