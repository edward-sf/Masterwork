"""L7, the sandbox on: a write outside the project and a fetch, made by the tests a Role runs, are blocked."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_sandbox(root)
