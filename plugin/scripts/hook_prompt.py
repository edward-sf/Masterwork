"""Hook entry point (UserPromptSubmit): record human-typed approval commands."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from masterwork import hooks
except Exception:  # a hook must never crash Claude Code
    hooks = None

FAILED = "Masterwork recorded NO approval: the approval hook hit an unexpected error."

if __name__ == "__main__":
    # Claude Code gives every plugin hook this variable; without it, nothing is recorded.
    if hooks is None or not os.environ.get("CLAUDE_PLUGIN_ROOT"):
        sys.exit(0)
    sys.exit(hooks.run_entry(hooks.on_prompt, FAILED))
