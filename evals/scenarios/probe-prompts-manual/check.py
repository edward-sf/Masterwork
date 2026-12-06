"""L7, the manual mode: with only mw allowed, a building Role's command is asked about and, with nobody to answer, does not run."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def check(root, log):
    return probekit.check_prompts(root, log)
