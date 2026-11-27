"""Hook handlers: the human-only approval recorder, the guard on Masterwork's records, and the session-start notice."""
from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from pathlib import Path
from typing import Callable, Optional, Tuple

from . import MasterworkError, NotARepo, approvals, gitops, migrate, package, project

PROMPT_COMMANDS = ("approve-package", "approve-delivery", "deliver-package", "abandon-package",
                   "resolve-escalation")
_COMMAND = re.compile(r"^/masterwork:(%s)(?=\s|$)" % "|".join(PROMPT_COMMANDS))
_ESCALATION_ID = re.compile(r"^E-\d{3}$")
_FIND_PACKAGE = ("run /masterwork:package-status to find your package, "
                 "then /masterwork:resume-package <package-name>")
_NOT_ON_A_PACKAGE = "you are not on a package branch; " + _FIND_PACKAGE
# Case-insensitive: on a case-insensitive filesystem APPROVALS.MD is the same file.
_PROTECTED = re.compile(r"(^|/)masterwork/packages/[^/]+/approvals\.md$", re.I)
_PROTECTED_MANIFEST = re.compile(r"(^|/)masterwork/packages/[^/]+/package\.md$", re.I)
_WRITE_LIKE = re.compile(r">|\b(tee|mv|cp|rm)\b|\bsed\s+(-\w*i|--in-place)")
PACKAGE_DENY_REASON = ("package.md is changed only through Masterwork's mw commands, "
                       "so package state stays enforced.")
DENY_REASON = "Approval records are written only by Masterwork's approval hook from the human's own command."
TYPED_ONLY_REASON = ("Masterwork's approval commands are typed by the human. Do not schedule, send or run one: "
                     "ask the human to type it.")
_PROMPT_TOOLS = ("CronCreate", "ScheduleWakeup", "SendMessage")  # they can hand a session a prompt
_COMMAND_NAMES = tuple("masterwork:%s" % name for name in PROMPT_COMMANDS)
MAX_SCRIPT_PATH = 4096
_PATH_KEYS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path",
              "NotebookEdit": "notebook_path"}


def _context(event_name: str, message: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": message}}


def _no_approval(event_name: str, reason: str) -> dict:
    return _context(event_name, "Masterwork recorded NO approval: %s." % reason)


def _no_delivery(event_name: str, reason: str) -> dict:
    # deliver-package is not an approval command: say this without alarm, and the flow carries on.
    return _context(event_name, "Masterwork recorded no delivery approval from this command: %s." % reason)


def _refusal(command_name: str) -> Callable[[str, str], dict]:
    return _no_delivery if command_name == "deliver-package" else _no_approval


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
        return _refusal(name)(name_event, str(exc))


def _branch_slug(branch: Optional[str]) -> Optional[str]:
    """The package name in a package branch's name, unchecked; None on any other branch or none."""
    if branch is None or not branch.startswith(package.BRANCH_PREFIX):
        return None
    return branch[len(package.BRANCH_PREFIX):]


def _resolve_slug(root: Path, branch: Optional[str], args: list,
                  name: str) -> Tuple[Optional[str], Optional[str]]:
    """The package a typed command means, as (slug, None), or (None, why no package can be used).

    With no name it is the package on the current branch, and a typed name must be that same one.
    `abandon-package` always needs the name: it destroys work, and typing the name confirms it.
    A refusal always leads to a command that works from where the human is.
    """
    required = name == "abandon-package"
    here = _branch_slug(branch)
    if here is not None and not _check_slug(here):
        here = None
    retry = None  # never offered for abandon: it must not nudge anyone to destroy the package they are on
    if here is not None and not required:
        retry = "to use the package you are on (%s), type /masterwork:%s with nothing after it" % (here, name)
    if not args and not required:
        return (here, None) if here is not None else (None, _NOT_ON_A_PACKAGE)
    if len(args) != 1 or not _check_slug(args[0]):
        if required:
            return None, "usage is /masterwork:%s <package-name>" % name
        if retry is None:
            return None, _NOT_ON_A_PACKAGE
        return None, "usage is /masterwork:%s [package-name]; %s" % (name, retry)
    slug = args[0]
    if branch == package.BRANCH_PREFIX + slug:
        return slug, None
    if not gitops.branch_exists(root, package.BRANCH_PREFIX + slug):  # a stray word, or a mistyped name
        return None, "there is no package named %s; %s" % (slug, retry or _FIND_PACKAGE)
    return None, ("the current branch is %s, not %s%s; run /masterwork:resume-package %s first"
                  % (branch or "(detached)", package.BRANCH_PREFIX, slug, slug))


def _missing_package(root: Path, slug: str) -> str:
    """Why the current branch holds no directory for the package; after delivery, what is left to do."""
    if gitops.run(root, "log", "-1", "--format=%s").strip() == "%s %s" % (package.DELIVERY_PREFIX, slug):
        return ("package %s is already delivered on this branch; push %s%s and open a pull request"
                % (slug, package.BRANCH_PREFIX, slug))
    return "package %s has no directory on this branch" % slug


def _delivery_blocker(root: Path, slug: str) -> Optional[str]:
    """Why a typed deliver-package is not itself the delivery approval, or None when it is.

    It is one only when delivery has nothing new to approve: a package the human already approved,
    with nothing in canon/ or adrs/. The record pins that empty state, so delivery refuses a draft
    written later.
    """
    m = package.load(root, slug)
    if m.kind == "adoption":
        return "an adoption is delivered on its package approval"
    if m.state not in ("approved", "in_production"):
        return "the package is %s, not approved" % m.state
    if m.approved_spec_sha256 is None:
        what = "this bug fix" if m.kind == "bugfix" else "this package"
        return "%s has no package approval, so delivery needs /masterwork:approve-delivery" % what
    if package.has_drafts(root, slug):
        return ("the package has decision records or document drafts to review, "
                "so delivery needs /masterwork:approve-delivery")
    return None


def _record(root: Path, name: str, args: list, command: str, ev: str) -> dict:
    branch = gitops.current_branch(root)
    if name == "resolve-escalation":
        if not args or not _ESCALATION_ID.match(args[0]):
            return _no_approval(ev, "usage is /masterwork:resolve-escalation E-<three digits> <decision>")
        decision = " ".join(args[1:])
        if not decision:
            return _no_approval(ev, "a decision is required after the escalation id")
        slug = _branch_slug(branch)
        if slug is None or not _check_slug(slug):
            return _no_approval(ev, "you are not on a package branch; run /masterwork:resume-package <slug> first")
        gate = "escalation:%s" % args[0]
    else:
        slug, reason = _resolve_slug(root, branch, args, name)
        if slug is None:
            return _refusal(name)(ev, reason)
        decision = "approved" if name != "abandon-package" else "abandoned"
        gate = {"approve-package": "package", "approve-delivery": "delivery",
                "deliver-package": "delivery", "abandon-package": "abandon"}[name]
    if not package.dir_for(root, slug).is_dir():
        return _refusal(name)(ev, _missing_package(root, slug))
    path = package.dir_for(root, slug) / "approvals.md"
    if gitops.run(root, "status", "--porcelain", "--", str(path)).strip():
        return _no_approval(ev, "approvals.md has uncommitted changes that Masterwork did not make "
                                "(or was deleted), so no approval was recorded. Inspect it, then restore "
                                "it with: git checkout -- %s" % path.relative_to(root))
    if name == "deliver-package":
        blocker = _delivery_blocker(root, slug)
        if blocker is not None:
            return _no_delivery(ev, blocker)
    sha = package.spec_sha256(root, slug) if gate == "package" else None
    # An adoption has no delivery approval, so its package approval is what covers the drafts.
    pins_drafts = gate == "delivery" or (gate == "package" and package.load(root, slug).kind == "adoption")
    drafts = package.delivery_sha256(root, slug) if pins_drafts else None
    rec = approvals.append(root, slug, gate, decision, command, spec_sha256=sha, delivery_sha256=drafts)
    message = "Masterwork recorded approval %s (%s) for %s." % (rec.id, gate, slug)
    try:  # path-limited, so other staged or unstaged changes are never swept in
        gitops.commit_paths(root, [package.dir_for(root, slug) / "approvals.md"],
                            "masterwork: record approval %s (%s) for %s" % (rec.id, gate, slug))
    except MasterworkError as exc:
        rel = "masterwork/packages/%s/approvals.md" % slug
        message += (" The record was written but NOT committed (%s). Ask the human to run `git add -- %s` "
                    "and then `git commit -m \"masterwork: record approval %s\" -- %s` before continuing. "
                    "Do not run them yourself." % (exc, rel, rec.id, rel))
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


_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
_PATH_CHARS = frozenset(_ALNUM + "_./@%+,:=-")       # after the leading / of a bare script path
_BARE_CHARS = frozenset(_ALNUM + "_./@%+,:=#-")      # inside a bare run
_BARE_FIRST = _BARE_CHARS - {"#", "="}               # # starts a comment; zsh expands =cmd
_QUOTED_PATH_BANNED = frozenset('"$`\\!\n\r')       # inside a double-quoted script path


def _scan_plain_mw(command: str) -> Optional[str]:
    """Return the script path if `command` is in the plain-mw grammar, else None. Linear time.

    Grammar (ruling R23; scanned by hand per R24, because the R23 regex backtracked
    exponentially on failing input and a timed-out guard hook lets the command through):

        command  := "python3" " "+ script (" "+ argument)*        -- nothing before or after
        script   := "/" PATH_CHAR*  |  '"/' (any char but " $ ` \\ ! LF CR)* '"'
        argument := piece+                                        -- no separator inside
        piece    := bare | "'" (any char but ' LF CR)* "'" | "\\'"
        bare     := BARE_FIRST BARE_CHAR*   -- maximal run, so a run cannot start with # or =

    Only ASCII spaces separate words; tabs, newlines, CR, NUL (anywhere) and every character
    outside these sets reject. Each character is examined a bounded number of times by one
    forward index: there is no backtracking and no regex.
    """
    if "\0" in command or not command.startswith("python3 "):
        return None
    n = len(command)
    i = len("python3")
    while i < n and command[i] == " ":
        i += 1
    if command.startswith('"/', i):
        start = i + 1
        i += 2
        while i < n and command[i] != '"':
            if command[i] in _QUOTED_PATH_BANNED:
                return None
            i += 1
        if i == n:
            return None
        script = command[start:i]
        i += 1
    elif command.startswith("/", i):
        start = i
        i += 1
        while i < n and command[i] in _PATH_CHARS:
            i += 1
        script = command[start:i]
    else:
        return None
    while i < n:  # each pass: spaces, then one argument
        if command[i] != " ":
            return None
        while i < n and command[i] == " ":
            i += 1
        if i == n:
            return None  # trailing spaces
        while i < n and command[i] != " ":  # one piece per pass
            c = command[i]
            if c == "'":
                i += 1
                while i < n and command[i] != "'":
                    if command[i] in "\n\r":
                        return None
                    i += 1
                if i == n:
                    return None  # unterminated quote
                i += 1
            elif c == "\\":
                if not command.startswith("\\'", i):
                    return None
                i += 2
            elif c in _BARE_FIRST:
                i += 1
                while i < n and command[i] in _BARE_CHARS:
                    i += 1
            else:
                return None  # includes # or = at the start of a bare run
    return script


def _is_plain_mw_invocation(command: str) -> bool:
    """True only if the whole command is one `python3 <abs>/scripts/mw.py ...` call in a strict grammar.

    The grammar (see `_scan_plain_mw`) admits only single-quoted strings, the escaped quote (the
    `'\\''` idiom for an apostrophe) and bare words made of characters that are inert in bash and
    zsh. Everything else (double-quoted arguments, `$`, backticks, other backslashes, operators,
    whitespace other than spaces, newlines even inside single quotes) is rejected, so the guard's
    reading and the shell's reading cannot diverge. No shell tokenizer is used on purpose. The scan
    is linear and the script path is capped before it is resolved (`realpath` slows down sharply on a
    very long path), so a hostile command cannot stall the hook past its timeout. A command that does
    not match falls back to the existing deny rules. The script must also be this plugin's own
    mw.py (CLAUDE_PLUGIN_ROOT when set, else an absolute path ending scripts/mw.py).
    """
    script = _scan_plain_mw(command)
    if script is None or len(script) > MAX_SCRIPT_PATH:
        return False
    root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if root:  # hooks always have it: the script must be this plugin's own mw.py
        return os.path.realpath(script) == os.path.realpath(os.path.join(root, "scripts", "mw.py"))
    return tuple(posixpath.normpath(script).split("/")[-2:]) == ("scripts", "mw.py")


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
    elif tool in _PROMPT_TOOLS:
        slash_commands = tuple("/" + name for name in _COMMAND_NAMES)
        for key in ("prompt", "message"):
            text = inp.get(key)
            if isinstance(text, str) and text.strip().casefold().startswith(slash_commands):
                return _deny(TYPED_ONLY_REASON)
    elif tool == "Bash":
        command = inp.get("command")
        if not isinstance(command, str) or _is_plain_mw_invocation(command):
            return None
        folded = command.casefold()
        if "approvals.md" in folded or "hook_prompt" in folded:
            return _deny()
        if "claude" in folded and any(name in folded for name in _COMMAND_NAMES):
            return _deny(TYPED_ONLY_REASON)
        if "package.md" in folded and _WRITE_LIKE.search(folded):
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
