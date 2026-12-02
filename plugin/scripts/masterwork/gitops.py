"""Read-only wrappers over the git command line. Masterwork never changes git state."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Dict, Optional, Tuple

from . import GitError, GuardError

READ_ONLY: Tuple[str, ...] = ("rev-parse", "status", "diff", "log", "ls-files", "var")
# A verb listed here runs only with exactly these arguments: `git var` gives the name for the next commit, and
# nothing else of git's settings.
FIXED: Dict[str, Tuple[str, ...]] = {"var": ("GIT_AUTHOR_IDENT",)}
REFUSED = ("mw does not run git %s in that form. Masterwork reads git only with rev-parse, status, diff, log, "
           "ls-files and one fixed form of var, and never changes it. This is a fault in the plugin, not in your "
           "project. Update the plugin, or report it.")


class NotText(GitError):
    """Git printed something that is not valid UTF-8 text, such as a file name in another encoding."""


def run(root: Path, *args: str) -> str:
    """Run one allowlisted git command; anything else is refused before git is started.

    A failure carries a fixed message naming the verb, never git's own text or the system's."""
    verb = args[0] if args else ""
    if verb not in READ_ONLY or (verb in FIXED and tuple(args[1:]) != FIXED[verb]):
        raise GuardError(REFUSED % verb)
    # GIT_OPTIONAL_LOCKS=0: a command that only reads must not take the index lock to refresh it, so
    # `git status` writes nothing in .git and never gets in the way of a git command the person is running.
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    try:
        proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                              env=env)
    except UnicodeDecodeError:
        raise NotText("git %s printed text that is not valid UTF-8" % verb) from None  # never the text itself
    except OSError:
        raise GitError("git %s failed" % verb) from None  # the system's message can name a folder
    if proc.returncode != 0:
        raise GitError("git %s failed" % verb)  # git's own text is never kept
    return proc.stdout


def toplevel(start: Path) -> Optional[Path]:
    """The top folder of the repository holding `start`, or None outside a repository."""
    try:
        out = run(start, "rev-parse", "--show-toplevel")
    except GitError:
        return None
    return Path(out.strip())


def author_name(root: Path) -> Optional[str]:
    """The name git would put on the person's next commit, or None: no git, no name, or a git failure.

    Only the text before the last ` <` is kept; the address, time and zone are dropped at once. The caller holds
    the name in memory for one check and never writes, hashes or prints it."""
    try:
        out = run(root, "var", "GIT_AUTHOR_IDENT")
    except GitError:
        return None
    at = out.rfind(" <")
    if at == -1:
        return None
    return out[:at].strip() or None
