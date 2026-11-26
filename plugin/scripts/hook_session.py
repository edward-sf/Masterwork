"""Hook entry point (SessionStart): read-only onboarding notice."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from masterwork import hooks
except Exception:  # a hook must never crash Claude Code
    hooks = None

if __name__ == "__main__":
    sys.exit(0 if hooks is None else hooks.run_entry(hooks.on_session_start, None, "SessionStart"))
