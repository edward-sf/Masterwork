"""Hook entry point (UserPromptSubmit): record human-typed approval commands."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from masterwork import hooks
except Exception:  # a hook must never crash Claude Code
    hooks = None

FAILED = "Masterwork recorded NO approval: the approval hook hit an unexpected error."

if __name__ == "__main__":
    sys.exit(0 if hooks is None else hooks.run_entry(hooks.on_prompt, FAILED))
