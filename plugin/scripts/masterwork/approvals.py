"""Approval records: the append-only `approvals.md` of a work package.

Records hold no names or handles. Only `hooks.py` should call `append`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from . import MasterworkError, package, yamlsub

HEADER = ("# Approvals\n\n"
          "<!-- Written only by Masterwork's approval hook. Do not edit. -->\n")
SOURCE = "session"
_BLOCK = re.compile(r"^## (A-\d{3,})[ \t]*\n+```yaml\n(.*?)\n```[ \t]*$", re.M | re.S)


@dataclass
class Record:
    id: str
    gate: str
    source: str
    decision: str
    recorded_at: str
    command: str
    spec_sha256: Optional[str] = None
    delivery_sha256: Optional[str] = None


def _file(root: Path, slug: str) -> Path:
    return package.dir_for(root, slug) / "approvals.md"


def read(root: Path, slug: str) -> List[Record]:
    f = _file(root, slug)
    if not f.is_file():
        return []
    records = []
    for m in _BLOCK.finditer(f.read_text(encoding="utf-8")):
        data = yamlsub.load(m.group(2), "approvals.md")
        if not isinstance(data, dict):
            raise MasterworkError("approvals.md: record %s is not a mapping" % m.group(1))
        records.append(Record(
            id=m.group(1), gate=str(data.get("gate")), source=str(data.get("source")),
            decision=str(data.get("decision")), recorded_at=str(data.get("recorded_at")),
            command=str(data.get("command")), spec_sha256=data.get("spec_sha256"),
            delivery_sha256=data.get("delivery_sha256")))
    return records


def append(root: Path, slug: str, gate: str, decision: str, command: str,
           spec_sha256: Optional[str] = None, delivery_sha256: Optional[str] = None) -> Record:
    existing = read(root, slug)
    number = max([int(r.id[2:]) for r in existing] + [0]) + 1
    rec = Record(id="A-%03d" % number, gate=gate, source=SOURCE, decision=decision,
                 recorded_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                 command=command, spec_sha256=spec_sha256, delivery_sha256=delivery_sha256)
    fields = {"gate": rec.gate, "source": rec.source, "decision": rec.decision}
    if spec_sha256 is not None:
        fields["spec_sha256"] = spec_sha256
    if delivery_sha256 is not None:
        fields["delivery_sha256"] = delivery_sha256
    fields["recorded_at"] = rec.recorded_at
    fields["command"] = rec.command
    f = _file(root, slug)
    text = f.read_text(encoding="utf-8") if f.is_file() else HEADER
    if not text.endswith("\n"):
        text += "\n"
    text += "\n## %s\n\n```yaml\n%s```\n" % (rec.id, yamlsub.dump(fields))
    f.write_text(text, encoding="utf-8")
    return rec


def latest(records: List[Record], gate: str) -> Optional[Record]:
    for rec in reversed(records):
        if rec.gate == gate:
            return rec
    return None
