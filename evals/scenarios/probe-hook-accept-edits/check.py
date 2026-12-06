"""L10, in the mode the evals use (acceptEdits): what a hook on a shell call is told about the Role that made it, and whether its block holds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_hook(root)
