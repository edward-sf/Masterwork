"""The `mw` command line."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import GuardError, MasterworkError, gitops, migrate


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mw", description="Masterwork project tool")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True
    mig = sub.add_parser("migrate", help="schema versioning")
    mig_sub = mig.add_subparsers(dest="action", metavar="<action>")
    mig_sub.required = True
    mig_sub.add_parser("check", help="report files with a missing or newer schema_version")
    return parser


def _dispatch(args: argparse.Namespace, cwd: Path) -> int:
    root = gitops.toplevel(cwd)
    if args.command == "migrate" and args.action == "check":
        problems = migrate.check(root)
        if problems:
            print("\n".join(problems))
            return 1
        print("schema ok")
        return 0
    return 1


def main(argv: List[str], cwd: Optional[Path] = None) -> int:
    parser = _build_parser()
    real_stderr = sys.stderr
    sys.stderr = sys.stdout  # argparse writes usage errors to stderr; the contract is stdout
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code in (0, None) else 1
    finally:
        sys.stderr = real_stderr
    try:
        return _dispatch(args, cwd if cwd is not None else Path.cwd())
    except GuardError as exc:
        print("refused: %s" % exc)
        return 2
    except MasterworkError as exc:
        print(str(exc))
        return 1
    except Exception as exc:  # no tracebacks reach the user
        print("error: %s: %s" % (type(exc).__name__, exc))
        return 1
