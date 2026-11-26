"""Command-line entry point."""
import argparse
from pathlib import Path

NOTES = Path.home() / ".pnote.txt"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pnote")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add", help="store a note")
    add.add_argument("text")
    sub.add_parser("list", help="print the notes")
    args = parser.parse_args(argv)
    if args.command == "add":
        with NOTES.open("a", encoding="utf-8") as f:
            f.write(args.text + "\n")
    elif NOTES.is_file():
        print(NOTES.read_text(encoding="utf-8"), end="")
