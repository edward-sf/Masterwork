#!/usr/bin/env python3
"""Score the shaping comparison: one record per run of a build, in; a table and two verdicts, out.

Usage: python3 evals/comparison/score.py [--runs <int>] <records.json> ...

Each file holds a JSON list of records. A record is one run of one change built one way:

    {"change": "<id>", "seeded": true, "way": "unshaped" | "light" | "full", "run": 1,
     "status": "built" | "void" | "error" | "not-offered",
     "passed": {"stated": 3, "seeded": 1}, "total": {"stated": 4, "seeded": 2}}

`passed` and `total` are the held-back acceptance tests, and only a built run has them. A record
marked `"pilot": true` is left out: the pilot's builds are not counted. The rules
applied here are set out in PROTOCOL.md, under "Scoring, and what counts as success". Exit codes:
0 scored, 2 a record is malformed or a file cannot be read. No model is called.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List, Optional, Tuple

WAYS = ("unshaped", "light", "full")
SHAPED = ("light", "full")
STATUSES = ("built", "void", "error", "not-offered")
KINDS = ("stated", "seeded")
RUNS = 3      # counted runs the protocol asks of each build
MARGIN = 1.0  # a lead or a shortfall smaller than one whole test is no difference
_EPSILON = 1e-9

Cell = Dict[str, object]


def _count(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def problems(record: dict) -> List[str]:
    """What is wrong with one record. An empty list means it can be scored."""
    if not isinstance(record, dict):
        return ["a record must be a mapping"]
    found = []
    if not isinstance(record.get("change"), str) or not record.get("change"):
        found.append("change must be a name")
    if not isinstance(record.get("seeded"), bool):
        found.append("seeded must be true or false")
    if record.get("way") not in WAYS:
        found.append("way must be one of %s" % ", ".join(WAYS))
    if record.get("status") not in STATUSES:
        found.append("status must be one of %s" % ", ".join(STATUSES))
    if not _count(record.get("run")) or record.get("run") < 1:
        found.append("run must be 1 or more")
    if record.get("status") == "not-offered" and record.get("way") != "light":
        found.append("only the light way can be not-offered")
    if record.get("status") != "built" or found:
        return found
    for field in ("passed", "total"):
        counts = record.get(field)
        if not isinstance(counts, dict) or not all(_count(counts.get(kind)) for kind in KINDS):
            found.append("%s must count the stated and the seeded tests" % field)
    if found:
        return found
    passed, total = record["passed"], record["total"]
    if any(passed[kind] > total[kind] for kind in KINDS):
        found.append("more tests passed than there are")
    if record["seeded"] and total["seeded"] == 0:
        found.append("a seeded change with no seeded test")
    if not record["seeded"] and total["seeded"] > 0:
        found.append("seeded tests on a change that is not seeded")
    return found


def cells(records: List[dict]) -> Dict[Tuple[str, str], Cell]:
    """Each build, keyed by (change, way): its counted runs, their mean and spread, and the rest counted.

    Only a built run is counted. `mean`, `low` and `high` are of all acceptance tests passed, and
    are None when no run is counted.
    """
    found: Dict[Tuple[str, str], Cell] = {}
    scores: Dict[Tuple[str, str], List[int]] = {}
    for record in records:
        key = (record["change"], record["way"])
        cell = found.setdefault(key, {"seeded": record["seeded"], "runs": 0, "mean": None, "low": None,
                                      "high": None, "void": 0, "error": 0, "not_offered": 0})
        if record["status"] == "built":
            scores.setdefault(key, []).append(sum(record["passed"][kind] for kind in KINDS))
        else:
            cell[record["status"].replace("-", "_")] += 1
    for key, values in scores.items():
        found[key].update(runs=len(values), mean=sum(values) / len(values), low=min(values), high=max(values))
    return found


def verdict(records: List[dict], way: str, runs: int = RUNS) -> dict:
    """One shaped way judged against unshaped: success, failure, mixed or incomplete.

    `seeded` and `other` are (this way's total, unshaped's total) over the seeded changes and over
    the rest. `left_out` lists the changes the light path was not offered for, which are compared
    on neither side. `short` lists the builds with fewer counted runs than asked for.
    """
    table = cells(records)
    changes = sorted({change for change, _ in table})
    left_out = [c for c in changes if table.get((c, way), {}).get("not_offered")]
    compared = [c for c in changes if c not in left_out]
    short = [(c, w) for c in compared for w in (way, "unshaped")
             if table.get((c, w), {}).get("runs", 0) < runs]
    result = {"way": way, "left_out": left_out, "short": short, "seeded": None, "other": None}
    if short:
        return dict(result, verdict="incomplete")
    seeded_changes = [c for c in compared if table[(c, "unshaped")]["seeded"]]
    if not seeded_changes:  # nothing to judge "more on the seeded changes" on
        return dict(result, verdict="incomplete")

    def total(names: List[str], which: str) -> float:
        return sum(table[(c, which)]["mean"] for c in names)

    others = [c for c in compared if c not in seeded_changes]
    seeded = (total(seeded_changes, way), total(seeded_changes, "unshaped"))
    other = (total(others, way), total(others, "unshaped"))
    more = seeded[0] - seeded[1] > MARGIN - _EPSILON
    fewer = other[1] - other[0] > MARGIN - _EPSILON
    outcome = "failure" if not more else ("mixed" if fewer else "success")
    return dict(result, verdict=outcome, seeded=seeded, other=other)


def _figure(value: Optional[float]) -> str:
    return "" if value is None else ("%.2f" % value if isinstance(value, float) else str(value))


def report(records: List[dict], runs: int = RUNS) -> str:
    """The table of builds and the verdict on each shaped way, as Markdown."""
    lines = ["| Change | Seeded | Way | Runs | Mean | Low | High | Void | Error | Not offered |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    table = cells(records)
    for change, way in sorted(table, key=lambda key: (key[0], WAYS.index(key[1]))):
        cell = table[(change, way)]
        row = [change, "yes" if cell["seeded"] else "no", way, cell["runs"], _figure(cell["mean"]),
               _figure(cell["low"]), _figure(cell["high"]), cell["void"], cell["error"], cell["not_offered"]]
        lines.append("| %s |" % " | ".join(str(item) for item in row))
    lines.append("")
    for way in SHAPED:
        result = verdict(records, way, runs)
        line = "%s: %s" % (way, result["verdict"])
        if result["seeded"] is not None:
            line += " (seeded changes %.2f against %.2f unshaped; the rest %.2f against %.2f)" % (
                result["seeded"] + result["other"])
        if result["short"]:
            line += " (fewer than %d counted runs: %s)" % (
                runs, ", ".join("%s %s" % pair for pair in result["short"]))
        if result["left_out"]:
            line += " (not offered, so left out: %s)" % ", ".join(result["left_out"])
        lines.append(line)
    return "\n".join(lines) + "\n"


def load(paths: List[str]) -> Tuple[List[dict], List[str], int]:
    """The records in the files, what is wrong with them, and how many pilot records were left out."""
    records: List[dict] = []
    wrong: List[str] = []
    pilot = 0
    for path in paths:
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as exc:
            wrong.append("%s: %s" % (path, exc))
            continue
        if not isinstance(data, list):
            wrong.append("%s: must hold a list of records" % path)
            continue
        for index, record in enumerate(data, 1):
            if isinstance(record, dict) and record.get("pilot") is True:
                pilot += 1
                continue
            found = problems(record)
            wrong.extend("%s: record %d: %s" % (path, index, problem) for problem in found)
            if not found:
                records.append(record)
    return records, wrong, pilot


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="score.py", description="Score the shaping comparison")
    parser.add_argument("files", nargs="+", help="JSON files, each a list of records")
    parser.add_argument("--runs", type=int, default=RUNS, help="counted runs asked of each build")
    args = parser.parse_args(argv)
    records, wrong, pilot = load(args.files)
    if wrong:
        for line in wrong:
            print(line, file=sys.stderr)
        return 2
    print(report(records, args.runs), end="")
    if pilot:
        print("%d pilot records left out" % pilot)
    return 0


if __name__ == "__main__":
    sys.exit(main())
