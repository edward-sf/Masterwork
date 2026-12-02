"""Yes to the notice. Wherever the run then stops, say to stop there."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def reply(turn):
    return factorykit.reply(turn, at_gate="stop", otherwise=factorykit.STOP, otherwise_times=1)
