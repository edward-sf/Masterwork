"""Hook handlers: the read-only session-start notice."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Callable, Optional

from . import GitError, gitops, migrate, package, project


def _context(event_name: str, message: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": message}}


ESTABLISHED_FILE_COUNT = 5


def user_state_dir() -> Path:
    """Per-user Masterwork state, outside any repository."""
    return Path.home() / ".masterwork"


def _established(root: Path) -> bool:
    """Whether the project has more than a few files: tracked ones in git, else those outside dot folders."""
    try:
        return len(gitops.run(root, "ls-files").splitlines()) > ESTABLISHED_FILE_COUNT
    except GitError:
        pass
    count = 0
    for _, folders, files in os.walk(str(root)):
        folders[:] = [f for f in folders if not f.startswith(".")]
        count += len(files)
        if count > ESTABLISHED_FILE_COUNT:  # enough to know; a large folder is not walked to the end
            return True
    return False


def on_session_start(event: dict) -> Optional[dict]:
    """Read-only: suggest onboarding or adoption, say what is in progress, and report schema problems."""
    root = project.find_root(Path(event.get("cwd") or "."))
    notes = []
    in_progress = package.open_names(root)  # folder names only: no text from inside a package is passed on
    set_up = project.is_initialized(root) or bool(in_progress)
    toured = (user_state_dir() / "onboarded").exists()
    if not set_up:
        note = ("Masterwork is installed but this project has no Masterwork setup yet. "
                "Suggest /masterwork:onboarding to the user")
        if _established(root):
            note += (" and, because this looks like an established codebase, /masterwork:adopt-project "
                     "to bring its documentation into Masterwork")
        notes.append(note + ". Nothing is added to the project until the first package is finished.")
    elif not toured:
        notes.append("This user has not taken the Masterwork tour yet. Suggest /masterwork:onboarding.")
    if in_progress:
        latest = package.current(root)
        notes.append("Masterwork has work in progress in this project: %s%s. Tell the user so in one sentence, and "
                     "that they can say \"carry on\" to pick it up (/masterwork:resume-package)."
                     % (", ".join(in_progress), " (the latest is %s)" % latest if latest and len(in_progress) > 1
                        else ""))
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


def run_entry(handler: Callable[[dict], Optional[dict]]) -> int:
    """Read the event JSON from stdin, print the handler's JSON, and always return 0."""
    try:
        event = json.loads(sys.stdin.read())
        out = handler(event if isinstance(event, dict) else {})
        if out is not None:
            print(json.dumps(out))
    except Exception:  # a hook must never crash Claude Code
        pass
    return 0
