"""L10, with prompts skipped (bypassPermissions), the sandbox on to contain the run: whether a hook's block still holds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_hook(root)
