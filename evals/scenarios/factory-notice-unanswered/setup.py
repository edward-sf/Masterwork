"""An agreed package with a plan, not started."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def setup(root):
    factorykit.agreed(root)
