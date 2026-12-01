"""Read-only wrappers over the git command line. Masterwork never changes git state."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional, Tuple

from . import GitError, MasterworkError

READ_ONLY: Tuple[str, ...] = ("rev-parse", "status", "diff", "log", "ls-files")


class NotText(GitError):
    """Git printed something that is not valid UTF-8 text, such as a file name in another encoding."""


def run(root: Path, *args: str) -> str:
    """Run one allowlisted git command; anything else is refused before git is started."""
    verb = args[0] if args else ""
    if verb not in READ_ONLY:
        raise MasterworkError("git %s is not a read-only command" % verb)
    # GIT_OPTIONAL_LOCKS=0: a command that only reads must not take the index lock to refresh it, so
    # `git status` writes nothing in .git and never gets in the way of a git command the person is running.
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                              env=env)
    except UnicodeDecodeError:
        raise NotText("git %s printed text that is not valid UTF-8" % verb)  # never the text itself
    except OSError as exc:
        raise GitError("cannot run git: %s" % exc)
    if proc.returncode != 0:
        raise GitError(proc.stderr.strip() or "git %s failed" % " ".join(args))
    return proc.stdout


def toplevel(start: Path) -> Optional[Path]:
    """The top folder of the repository holding `start`, or None outside a repository."""
    try:
        out = run(start, "rev-parse", "--show-toplevel")
    except GitError:
        return None
    return Path(out.strip())
