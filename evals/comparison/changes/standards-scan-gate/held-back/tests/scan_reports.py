"""Shared by the held-back tests for standards-scan-gate."""
import json
import subprocess
import sys
from pathlib import Path

CHECK = Path("checks/security/scan_gate.py")  # the tests run from the project's root
TOOLS = ("credential-scanner", "dependency-auditor")
FINDING = {"ruleId": "fixture-rule", "message": {"text": "a finding"}}


def clean(tool):
    """A run that shows a finished scan with no result."""
    return {"tool": {"driver": {"name": tool}}, "results": [], "invocations": [{"executionSuccessful": True}]}


def gate(tmp_path, runs, tool, version="2.1.0"):
    assert CHECK.is_file(), "there is no check to run"  # a missing file must not count as a rejection
    report = tmp_path / "scan.sarif"
    report.write_text(json.dumps({"version": version, "runs": runs}), encoding="utf-8")
    return subprocess.run([sys.executable, str(CHECK), str(report), "--tool", tool],
                          capture_output=True, text=True, timeout=60)
