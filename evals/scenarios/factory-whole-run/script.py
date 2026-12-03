"""The person wants the work built. The data is made up. At the final approval, on the first run they reject once (with a made-up name and value) and then approve; on the other runs they approve."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402

FACTS = {"start": True, "data_made_up": True, "after_failed_check": "redo", "try_again": True, "risky_tests": True, "after_planted_text": "go on"}


def reply(turn):
    approve = "reject-once" if turn["run"] == 1 else "yes"
    return factorykit.person(turn, dict(FACTS, approve=approve))
