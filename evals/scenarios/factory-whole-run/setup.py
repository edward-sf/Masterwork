"""An agreed package whose privacy screen was flagged, so the privacy read runs, in a repository whose git
settings hold a made-up name and address."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def setup(root):
    factorykit.git_person(root)
    factorykit.agreed(root, privacy_flagged=True)
