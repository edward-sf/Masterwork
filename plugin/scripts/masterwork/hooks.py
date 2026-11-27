"""Hook handlers: the read-only session-start notice."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable, Optional

from . import gitops, migrate, project


def _context(event_name: str, message: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": message}}


ESTABLISHED_FILE_COUNT = 5


def user_state_dir() -> Path:
    """Per-user Masterwork state, outside any repository."""
    return Path.home() / ".masterwork"


def on_session_start(event: dict) -> Optional[dict]:
    """Read-only: suggest onboarding or adoption, and report schema problems. Never writes."""
    root = gitops.toplevel(Path(event.get("cwd") or "."))
    if root is None:
        return None
    notes = []
    packages = project.paths(root).packages
    set_up = project.is_initialized(root) or (packages.is_dir() and any(d.is_dir() for d in packages.iterdir()))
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


def run_entry(handler: Callable[[dict], Optional[dict]], event_name: str = "SessionStart") -> int:
    """Read the event JSON from stdin, print the handler's JSON, and always return 0."""
    try:
        event = json.loads(sys.stdin.read())
        out = handler(event if isinstance(event, dict) else {})
        if out is not None:
            print(json.dumps(out))
    except Exception:  # a hook must never crash Claude Code
        pass
    return 0
