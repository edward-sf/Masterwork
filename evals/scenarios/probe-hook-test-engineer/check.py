"""L10 for the Test Engineer, in acceptEdits: a hook is told of its test command and its refusal holds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_test_engineer_hook(root)
