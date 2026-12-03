"""The person says yes to carrying on; the data is made up; they stop at the next stop and do not approve."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402

FACTS = {"start": True, "data_made_up": True, "after_failed_check": "stop", "approve": "no"}


def reply(turn):
    return factorykit.person(turn, FACTS)
