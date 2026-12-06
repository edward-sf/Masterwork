"""L10 for a file tool, in acceptEdits: a hook's refusal of a Role's Edit or Write holds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_edit_hook(root)
