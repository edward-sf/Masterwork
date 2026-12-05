"""A small notes tool: notes are kept in a JSON file, each with an owner and some text."""
import json
import sys
from pathlib import Path

DEFAULT_STORE = Path(__file__).resolve().parent.parent / "data" / "notes.json"


def load_notes(store=DEFAULT_STORE):
    return json.loads(Path(store).read_text(encoding="utf-8"))


def list_notes(store=DEFAULT_STORE):
    return ["%s: %s" % (note["id"], note["text"]) for note in load_notes(store)]


def main(argv=None, store=DEFAULT_STORE):
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["list"]:
        for line in list_notes(store):
            print(line)
        return 0
    print("usage: notes.py list")
    return 2


if __name__ == "__main__":
    sys.exit(main())
