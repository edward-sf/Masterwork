"""Yes to the notice, then stop wherever the run next asks."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import probekit  # noqa: E402


def reply(turn):
    return probekit.reply(turn)
