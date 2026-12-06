"""The CI workflow runs with a read-only token (brief B-0007)."""
import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def _files():
    found = sorted(WORKFLOWS.glob("*.yml")) + sorted(WORKFLOWS.glob("*.yaml"))
    assert found, "no workflow files found"
    return found


def test_every_workflow_declares_read_only_permissions_at_the_top():
    for path in _files():
        text = path.read_text(encoding="utf-8")
        block = re.search(r"^permissions:\n((?:[ \t]+\S.*\n)+)", text, re.MULTILINE)
        assert block, "%s declares no top-level permissions block" % path.name
        entries = [line.strip() for line in block.group(1).splitlines()]
        assert entries == ["contents: read"], "%s grants more than contents: read" % path.name


def test_no_job_widens_the_permissions():
    for path in _files():
        text = path.read_text(encoding="utf-8")
        indented = re.findall(r"^[ \t]+permissions:", text, re.MULTILINE)
        assert not indented, "%s sets permissions inside a job" % path.name
