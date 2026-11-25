"""Masterwork plugin runtime (Python 3.9 standard library only)."""
from __future__ import annotations


class MasterworkError(Exception):
    """Base class for user-facing errors: shown as a message, never a traceback."""
