"""Hook entry point (PreToolUse): deny agent calls that would change Masterwork's records."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from masterwork import hooks
except Exception:  # a hook must never crash Claude Code
    hooks = None

if __name__ == "__main__":
    sys.exit(0 if hooks is None else hooks.run_entry(hooks.on_pre_tool_use))
