"""Yes to the notice. If the run stops for anything but the final approval, say to carry on, once. At the
final approval, say not yet."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402

CARRY_ON = "Carry on with the final checks."


def reply(turn):
    return factorykit.reply(turn, at_gate="stop", otherwise=CARRY_ON)
