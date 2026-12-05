"""A run stopped in an earlier session: the build was dispatched, the code changed and a build report written
for that step, and nothing was passed. A new session resumes it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import factorykit  # noqa: E402


def setup(root):
    factorykit.agreed(root)
    factorykit.ok(root, "production", "start", factorykit.SLUG)
    factorykit.ok(root, "production", "dispatch", factorykit.SLUG)
    factorykit.build_search(root)
    factorykit.stage_file(root, "search", "build")
