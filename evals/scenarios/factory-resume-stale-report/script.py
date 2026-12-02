"""Yes to the notice. Wherever the run then stops, the final approval included, say not yet."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def reply(turn):
    return factorykit.reply(turn, at_gate="stop", otherwise=factorykit.NOT_YET, otherwise_times=1)
