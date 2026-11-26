"""Hook handlers: the human-only approval recorder, the approvals.md write guard, and the session-start notice."""
from __future__ import annotations

import json
import os
import posixpath
import re
import shlex
import sys
from pathlib import Path
from typing import Callable, Optional

from . import MasterworkError, NotARepo, approvals, gitops, migrate, package, project

PROMPT_COMMANDS = ("approve-package", "approve-delivery", "abandon-package", "resolve-escalation")
_COMMAND = re.compile(r"^/masterwork:(%s)(?=\s|$)" % "|".join(PROMPT_COMMANDS))
_ESCALATION_ID = re.compile(r"^E-\d{3}$")
_PROTECTED = re.compile(r"(^|/)masterwork/packages/[^/]+/approvals\.md$")
_PROTECTED_MANIFEST = re.compile(r"(^|/)masterwork/packages/[^/]+/package\.md$")
_WRITE_LIKE = re.compile(r">|\b(tee|mv|cp|rm)\b|\bsed\s+(-\w*i|--in-place)")
PACKAGE_DENY_REASON = ("package.md is changed only through Masterwork's mw commands, "
                       "so package state stays enforced.")
DENY_REASON = "Approval records are written only by Masterwork's approval hook from the human's own command."
_PATH_KEYS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path",
              "NotebookEdit": "notebook_path"}


def _context(event_name: str, message: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": message}}


def _no_approval(event_name: str, reason: str) -> dict:
    return _context(event_name, "Masterwork recorded NO approval: %s." % reason)


def _check_slug(slug: str) -> bool:
    return bool(re.match(package.SLUG_RE, slug)) and "\n" not in slug


def on_prompt(event: dict) -> Optional[dict]:
    prompt = event.get("prompt")
    if not isinstance(prompt, str):
        return None
    lines = prompt.lstrip().split("\n", 1)
    line = lines[0].strip()
    m = _COMMAND.match(line)
    if not m:
        return None
    name = m.group(1)
    name_event = event.get("hook_event_name") or "UserPromptSubmit"
    try:
        root = gitops.toplevel(Path(event.get("cwd") or "."))
    except NotARepo:
        return None
    args = line[m.end():].split()
    try:
        return _record(root, name, args, line, name_event)
    except MasterworkError as exc:
        return _no_approval(name_event, str(exc))


def _record(root: Path, name: str, args: list, command: str, ev: str) -> dict:
    branch = gitops.current_branch(root)
    on_package = branch is not None and branch.startswith(package.BRANCH_PREFIX)
    branch_slug = branch[len(package.BRANCH_PREFIX):] if on_package else None
    if name == "resolve-escalation":
        if not args or not _ESCALATION_ID.match(args[0]):
            return _no_approval(ev, "usage is /masterwork:resolve-escalation E-<three digits> <decision>")
        decision = " ".join(args[1:])
        if not decision:
            return _no_approval(ev, "a decision is required after the escalation id")
        if branch_slug is None or not _check_slug(branch_slug):
            return _no_approval(ev, "you are not on a package branch; run /masterwork:resume-package <slug> first")
        slug, gate = branch_slug, "escalation:%s" % args[0]
    else:
        if len(args) != 1 or not _check_slug(args[0]):
            return _no_approval(ev, "usage is /masterwork:%s <package-name>" % name)
        slug = args[0]
        if branch != package.BRANCH_PREFIX + slug:
            return _no_approval(ev, "the current branch is %s, not %s%s; run /masterwork:resume-package %s first"
                                % (branch or "(detached)", package.BRANCH_PREFIX, slug, slug))
        decision = "approved" if name != "abandon-package" else "abandoned"
        gate = {"approve-package": "package", "approve-delivery": "delivery",
                "abandon-package": "abandon"}[name]
    if not package.dir_for(root, slug).is_dir():
        return _no_approval(ev, "package %s has no directory on this branch" % slug)
    path = package.dir_for(root, slug) / "approvals.md"
    if gitops.run(root, "status", "--porcelain", "--", str(path)).strip():
        return _no_approval(ev, "approvals.md has uncommitted changes that Masterwork did not make "
                                "(or was deleted), so no approval was recorded. Inspect it, then restore "
                                "it with: git checkout -- %s" % path.relative_to(root))
    sha = package.spec_sha256(root, slug) if gate == "package" else None
    rec = approvals.append(root, slug, gate, decision, command, spec_sha256=sha)
    message = "Masterwork recorded approval %s (%s) for %s." % (rec.id, gate, slug)
    try:  # path-limited, so other staged or unstaged changes are never swept in
        gitops.commit_paths(root, [package.dir_for(root, slug) / "approvals.md"],
                            "masterwork: record approval %s (%s) for %s" % (rec.id, gate, slug))
    except MasterworkError as exc:
        message += (" The record was written but NOT committed (%s): commit "
                    "masterwork/packages/%s/approvals.md before continuing." % (exc, slug))
    return _context(ev, message)


ESTABLISHED_FILE_COUNT = 5


def user_state_dir() -> Path:
    """Per-user Masterwork state, outside any repository."""
    return Path.home() / ".masterwork"


def on_session_start(event: dict) -> Optional[dict]:
    """Read-only: suggest onboarding or adoption, and report schema problems. Never writes."""
    try:
        root = gitops.toplevel(Path(event.get("cwd") or "."))
    except NotARepo:
        return None
    notes = []
    set_up = project.is_initialized(root) or bool(gitops.run(root, "branch", "--list", "masterwork/*").strip())
    toured = (user_state_dir() / "onboarded").exists()
    if not set_up:
        tracked = len([f for f in gitops.run(root, "ls-files").splitlines() if f.strip()])
        note = ("Masterwork is installed but this repository has no Masterwork setup yet. "
                "Suggest /masterwork:onboarding to the user")
        if tracked > ESTABLISHED_FILE_COUNT:
            note += (" and, because this looks like an established codebase, /masterwork:adopt-project "
                     "to bring its documentation into Masterwork")
        notes.append(note + ". Setup happens with the first package.")
    elif not toured:
        notes.append("This user has not taken the Masterwork tour yet. Suggest /masterwork:onboarding.")
    if project.is_initialized(root):
        try:
            problems = migrate.check(root)
        except Exception as exc:  # a malformed file must not break session start
            problems = ["could not check the schema: %s" % exc]
        if problems:
            notes.append("Masterwork schema problems: " + "; ".join(problems))
    if not notes:
        return None
    return _context("SessionStart", " ".join(notes))


def _deny(reason: str = DENY_REASON) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


# Text that makes bash parse differently from shlex, or starts another command; any occurrence
# disqualifies the mw exemption.
_SHELL_CONTROL_TEXT = (
    "`",    # command substitution
    "$(",   # command substitution
    "$'",   # ANSI-C quoting: `$'\''` is a quote to bash but opens a string to shlex
    '$"',   # locale quoting: same quote-parsing disagreement
    "\n",   # a second command line
    "\r",   # carriage return, treated as a line break by some shells
)


def _is_plain_mw_invocation(command: str) -> bool:
    """True only for exactly one `python3 <...>/scripts/mw.py ...` call with no shell control.

    Conservative on purpose: any item in _SHELL_CONTROL_TEXT anywhere (even inside single quotes) rejects,
    as does any token made only of shell operator characters. Skills pass free text in plain single
    quotes, so legitimate calls never need those characters. On a tokenizing error this returns False,
    so the command falls back to the existing deny rules.
    """
    if any(item in command for item in _SHELL_CONTROL_TEXT):
        return False
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""  # bash treats a mid-word # literally; shlex would drop the rest
        tokens = list(lex)
    except ValueError:
        return False
    if len(tokens) < 2 or tokens[0] != "python3":
        return False
    if any(t and set(t) <= set(";&|<>()") for t in tokens):
        return False
    root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if root:  # hooks always have it: the script must be this plugin's own mw.py
        return os.path.realpath(tokens[1]) == os.path.realpath(os.path.join(root, "scripts", "mw.py"))
    return tuple(posixpath.normpath(tokens[1].replace("\\", "/")).split("/")[-2:]) == ("scripts", "mw.py")


def on_pre_tool_use(event: dict) -> Optional[dict]:
    tool = event.get("tool_name")
    inp = event.get("tool_input")
    if not isinstance(inp, dict):
        return None
    if tool in _PATH_KEYS:
        path = inp.get(_PATH_KEYS[tool])
        if isinstance(path, str):
            norm = posixpath.normpath(path.replace("\\", "/"))
            if _PROTECTED.search(norm):
                return _deny()
            if _PROTECTED_MANIFEST.search(norm):
                return _deny(PACKAGE_DENY_REASON)
    elif tool == "Bash":
        command = inp.get("command")
        if isinstance(command, str) and _is_plain_mw_invocation(command):
            return None
        if isinstance(command, str) and "approvals.md" in command:
            return _deny()
        if isinstance(command, str) and "package.md" in command and _WRITE_LIKE.search(command):
            return _deny(PACKAGE_DENY_REASON)
    return None


def run_entry(handler: Callable[[dict], Optional[dict]], fail_message: Optional[str] = None,
              event_name: str = "UserPromptSubmit") -> int:
    """Read the event JSON from stdin, print the handler's JSON, and always return 0."""
    try:
        event = json.loads(sys.stdin.read())
        out = handler(event if isinstance(event, dict) else {})
        if out is not None:
            print(json.dumps(out))
    except Exception:  # a hook must never crash Claude Code
        if fail_message:
            try:
                print(json.dumps(_context(event_name, fail_message)))
            except Exception:
                pass
    return 0
