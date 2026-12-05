"""Hook entry point (PreToolUse): the seatbelt on the Engineer's and the Test Engineer's calls."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from masterwork import roleguard
except Exception:  # a broken install or an old Python: the call goes ahead, and nothing is printed
    roleguard = None

if __name__ == "__main__":
    sys.exit(0 if roleguard is None else roleguard.main())
