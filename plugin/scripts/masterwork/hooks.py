"""Hook handlers: the read-only session-start notice."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Callable, List, Optional

from . import GitError, gitops, migrate, package, project


def _context(event_name: str, message: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event_name, "additionalContext": message}}


ESTABLISHED_FILE_COUNT = 5
NOTICE_NAMES = 10  # the most package names the notice gives, in all
SCHEMA_FAILED = "could not check the schema"
RELAY = "Tell the user in one sentence, and that mw migrate check lists them."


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


def _shown(in_progress: List[str], latest: Optional[str], troubled: List[str]) -> List[str]:
    """At most NOTICE_NAMES names, chosen by priority (the latest, then those with a schema problem, then the
    rest) and given in name order."""
    chosen: List[str] = []
    for name in ([latest] if latest else []) + troubled + in_progress:
        if name in in_progress and name not in chosen and len(chosen) < NOTICE_NAMES:
            chosen.append(name)
    return sorted(chosen)


def on_session_start(event: dict) -> Optional[dict]:
    """Read-only: suggest onboarding or adoption, say what is in progress, and report schema problems.

    Everything passed on is fixed text, package names that passed the name test, and numbers."""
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
    problems: List[migrate.Problem] = []
    if set_up:
        try:
            problems = migrate.found(root)
        except Exception:  # a malformed file must not break session start, and its text is never passed on
            problems = [migrate.Problem(None, SCHEMA_FAILED)]
    shown: List[str] = []
    if in_progress:
        latest = package.current(root)
        troubled = sorted({p.package for p in problems if p.package})
        shown = _shown(in_progress, latest, troubled)
        more = len(in_progress) - len(shown)
        notes.append("Masterwork has work in progress in this project: %s%s%s. Tell the user so in one sentence, "
                     "and that they can say \"carry on\" to pick it up (/masterwork:resume-package)."
                     % (", ".join(shown), " and %d more" % more if more else "",
                        " (the latest is %s)" % latest if latest and len(in_progress) > 1 else ""))
    if problems:
        listed = [p.text for p in problems if p.package is None or p.package in shown]
        left = len(problems) - len(listed)
        note = "Masterwork schema problems: " + "; ".join(listed)
        if left:
            note += "%sand %d more problem%s in packages not named here" % ("; " if listed else "", left,
                                                                         "" if left == 1 else "s")
        notes.append(note + ". " + RELAY)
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
