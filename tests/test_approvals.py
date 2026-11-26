from __future__ import annotations

import re

from masterwork import approvals, package
from conftest import run_mw


def test_read_empty(feature_pkg):
    assert approvals.read(feature_pkg, "export-csv") == []


def test_append_creates_file_with_header_and_roundtrips(feature_pkg):
    rec = approvals.append(feature_pkg, "export-csv", "package", "approved",
                           "/masterwork:approve-package export-csv", spec_sha256="ab" * 32)
    text = (package.dir_for(feature_pkg, "export-csv") / "approvals.md").read_text(encoding="utf-8")
    assert text.startswith("# Approvals\n")
    assert "<!-- Written only by Masterwork's approval hook. Do not edit. -->" in text
    assert "## A-001" in text and "```yaml" in text
    assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", rec.recorded_at)
    assert approvals.read(feature_pkg, "export-csv") == [rec]
    assert rec.source == "session" and rec.spec_sha256 == "ab" * 32


def test_record_without_spec_hash_and_awkward_decision(feature_pkg):
    rec = approvals.append(feature_pkg, "export-csv", "escalation:E-002", "Use: the 'blue' one # ok",
                           "/masterwork:resolve-escalation E-002 Use: the 'blue' one # ok")
    got = approvals.read(feature_pkg, "export-csv")[0]
    assert got == rec and got.spec_sha256 is None and got.decision == "Use: the 'blue' one # ok"


def test_ids_increment_and_latest(feature_pkg):
    approvals.append(feature_pkg, "export-csv", "package", "approved", "c1", spec_sha256="0" * 64)
    approvals.append(feature_pkg, "export-csv", "delivery", "approved", "c2")
    approvals.append(feature_pkg, "export-csv", "package", "approved", "c3", spec_sha256="1" * 64)
    recs = approvals.read(feature_pkg, "export-csv")
    assert [r.id for r in recs] == ["A-001", "A-002", "A-003"]
    assert approvals.latest(recs, "package").id == "A-003"
    assert approvals.latest(recs, "abandon") is None


def test_cli_approvals_list(feature_pkg):
    assert run_mw(feature_pkg, "approvals", "list", "export-csv") == (0, "no approvals\n")
    rec = approvals.append(feature_pkg, "export-csv", "delivery", "approved", "c")
    code, out = run_mw(feature_pkg, "approvals", "list", "export-csv")
    assert code == 0 and out == "A-001  delivery  approved  %s\n" % rec.recorded_at


def test_cli_approvals_list_bad_slug(feature_pkg):
    code, out = run_mw(feature_pkg, "approvals", "list", "Bad Slug")
    assert code == 2 and out.startswith("refused: ")
