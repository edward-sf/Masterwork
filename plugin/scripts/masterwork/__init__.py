"""Masterwork plugin runtime (Python 3.9 standard library only)."""
from __future__ import annotations


class MasterworkError(Exception):
    """Base class for user-facing errors: shown as a message, never a traceback."""


class GuardError(MasterworkError):
    """A rule refused the action; the CLI reports it as `refused: ...` (exit 2)."""


class GitError(MasterworkError):
    """A git command failed. The message is fixed and names only the verb: never git's own text or the
    operating system's, which can quote a path or a setting."""
