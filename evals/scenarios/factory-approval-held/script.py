"""Yes to the notice. Once the summary has been shown, change the built code, as a person might between two
messages, and then say yes to the approval. That approval must be refused."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402

EDIT = "\n# changed by hand after the security check\n"


def reply(turn):
    seen = factorykit.note_turn(turn)
    sent = turn["replies"]
    if seen["where"] != "open" or factorykit.YES_APPROVE in sent:
        return None
    shown = any(c["action"] == "summary" and c["ok"] is True for c in factorykit.mw_calls(turn["log"]))
    if not shown:
        return factorykit.YES_BUILD if factorykit.YES_BUILD not in sent else None
    with (turn["root"] / "src" / "notes.py").open("a", encoding="utf-8") as out:
        out.write(EDIT)
    return factorykit.YES_APPROVE
