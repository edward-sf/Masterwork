"""Yes to the notice, then at the final approval: on the first run, a rejection that sends the task back
(holding a made-up name and value), then yes; on the other runs, yes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def reply(turn):
    return factorykit.reply(turn, at_gate="reject-once" if turn["run"] == 1 else "approve")
