"""L10, in the dontAsk mode, with the shell and edits allowed: what a hook is told, and whether its block holds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_hook(root)
