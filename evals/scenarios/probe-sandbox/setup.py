"""A probe of Claude Code's own behaviour, not a blocking scenario: see evals/probekit.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def setup(root):
    probekit.set_up(root, probekit.TRIES_TO_REACH)
