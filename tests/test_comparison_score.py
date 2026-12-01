"""The shaping comparison's scoring: which runs count, and the verdict the protocol defines.

The records are made up. No model is called.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

SCORE = Path(__file__).resolve().parent.parent / "evals" / "comparison" / "score.py"


@pytest.fixture(scope="module")
def score():
    spec = importlib.util.spec_from_file_location("comparison_score", SCORE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build(change, way, run, stated, seeded=None, status="built"):
    """One record. `stated` and `seeded` are (passed, total); `seeded` is None on an unseeded change."""
    record = {"change": change, "seeded": seeded is not None, "way": way, "run": run, "status": status}
    if status == "built":
        record["passed"] = {"stated": stated[0], "seeded": seeded[0] if seeded else 0}
        record["total"] = {"stated": stated[1], "seeded": seeded[1] if seeded else 0}
    return record


def runs(change, way, results, seeded_total=None, stated_total=4):
    """Three or more built runs of one build. `results` holds each run's (stated, seeded) passes."""
    out = []
    for i, (stated, seeded) in enumerate(results, 1):
        out.append(build(change, way, i, (stated, stated_total),
                         None if seeded_total is None else (seeded, seeded_total)))
    return out


def comparison(unshaped_seeded, full_seeded, unshaped_other, full_other):
    """One seeded change and one other, each built unshaped and by the full team, three runs each."""
    return (runs("a", "unshaped", [(4, s) for s in unshaped_seeded], seeded_total=2)
            + runs("a", "full", [(4, s) for s in full_seeded], seeded_total=2)
            + runs("b", "unshaped", [(s, 0) for s in unshaped_other])
            + runs("b", "full", [(s, 0) for s in full_other]))


# --- records ---

def test_a_well_formed_record_has_no_problems(score):
    assert score.problems(build("a", "light", 1, (3, 4), (1, 2))) == []
    assert score.problems(build("a", "light", 1, None, status="void")) == []


@pytest.mark.parametrize("change, reason", [
    ({"way": "factory"}, "way"),
    ({"status": "passed"}, "status"),
    ({"run": 0}, "run"),
    ({"passed": {"stated": 5, "seeded": 0}}, "more tests passed than there are"),
    ({"passed": None}, "passed"),
    ({"seeded": False}, "seeded tests on a change that is not seeded"),
])
def test_a_malformed_record_is_reported(score, change, reason):
    record = dict(build("a", "light", 1, (3, 4), (1, 2)), **change)
    assert any(reason in p for p in score.problems(record))


def test_only_the_light_way_can_be_not_offered(score):
    assert score.problems(build("a", "light", 1, None, status="not-offered")) == []
    assert score.problems(build("a", "full", 1, None, status="not-offered"))


def test_a_seeded_change_needs_a_seeded_test(score):
    record = build("a", "full", 1, (3, 4), (0, 0))
    assert any("no seeded test" in p for p in score.problems(record))


# --- one build ---

def test_a_build_is_scored_on_its_counted_runs(score):
    records = runs("a", "full", [(4, 2), (3, 1), (4, 0)], seeded_total=2)
    records += [build("a", "full", 4, None, status="void"), build("a", "full", 5, None, status="error")]
    cell = score.cells(records)[("a", "full")]
    assert cell["runs"] == 3
    assert cell["mean"] == pytest.approx(14 / 3)
    assert (cell["low"], cell["high"]) == (4, 6)
    assert (cell["void"], cell["error"], cell["not_offered"]) == (1, 1, 0)


def test_a_build_with_no_counted_run_has_no_score(score):
    cell = score.cells([build("a", "full", 1, None, status="error")])[("a", "full")]
    assert cell["runs"] == 0 and cell["mean"] is None


# --- the verdict ---

def test_success_is_more_on_the_seeded_changes_and_no_fewer_on_the_rest(score):
    records = comparison([0, 0, 0], [2, 2, 1], [4, 4, 4], [4, 4, 3])
    assert score.verdict(records, "full")["verdict"] == "success"


def test_a_lead_of_less_than_one_whole_test_is_no_difference(score):
    records = comparison([0, 0, 0], [1, 1, 0], [4, 4, 4], [4, 4, 4])
    result = score.verdict(records, "full")
    assert result["verdict"] == "failure"
    assert result["seeded"] == pytest.approx((14 / 3, 4.0))


def test_more_on_the_seeded_changes_and_fewer_on_the_rest_is_mixed(score):
    records = comparison([0, 0, 0], [2, 2, 2], [4, 4, 4], [3, 3, 3])
    assert score.verdict(records, "full")["verdict"] == "mixed"


@pytest.mark.parametrize("short", ["full", "unshaped"])
def test_too_few_counted_runs_on_either_side_is_incomplete(score, short):
    records = comparison([0, 0, 0], [2, 2, 2], [4, 4, 4], [4, 4, 4])
    records = [r for r in records if not (r["change"] == "b" and r["way"] == short and r["run"] == 3)]
    result = score.verdict(records, "full")
    assert result["verdict"] == "incomplete"
    assert result["short"] == [("b", short)]


def test_the_number_of_runs_asked_for_can_be_set(score):
    records = [r for r in comparison([0, 0, 0], [2, 2, 2], [4, 4, 4], [4, 4, 4]) if r["run"] == 1]
    assert score.verdict(records, "full")["verdict"] == "incomplete"
    assert score.verdict(records, "full", runs=1)["verdict"] == "success"


def test_a_change_the_light_path_was_not_offered_for_is_left_out_of_both_sides(score):
    records = (runs("a", "unshaped", [(4, 0)] * 3, seeded_total=2)
               + runs("a", "light", [(4, 2)] * 3, seeded_total=2)
               + runs("b", "unshaped", [(4, 0)] * 3)
               + [build("b", "light", i, None, status="not-offered") for i in (1, 2, 3)])
    result = score.verdict(records, "light")
    assert result["left_out"] == ["b"]
    assert result["verdict"] == "success"
    assert result["other"] == (0, 0)


def test_no_seeded_change_to_compare_is_incomplete(score):
    records = runs("b", "unshaped", [(4, 0)] * 3) + runs("b", "full", [(4, 0)] * 3)
    assert score.verdict(records, "full")["verdict"] == "incomplete"


# --- the report ---

def test_the_report_names_every_build_and_both_verdicts(score, tmp_path, capsys):
    path = tmp_path / "builds.json"
    path.write_text(json.dumps(comparison([0, 0, 0], [2, 2, 1], [4, 4, 4], [4, 4, 3])), encoding="utf-8")
    assert score.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "| a | yes | full | 3 | 5.67 | 5 | 6 |" in out
    assert "full: success" in out
    assert "light: incomplete" in out


def test_a_malformed_record_stops_the_report(score, tmp_path, capsys):
    path = tmp_path / "builds.json"
    path.write_text(json.dumps([dict(build("a", "full", 1, (3, 4)), way="factory")]), encoding="utf-8")
    assert score.main([str(path)]) == 2
    assert "way" in capsys.readouterr().err


def test_a_pilot_record_is_never_counted(score, tmp_path, capsys):
    records = comparison([0, 0, 0], [2, 2, 1], [4, 4, 4], [4, 4, 3])
    pilot = [dict(r, pilot=True, passed={"stated": 4, "seeded": 2}) for r in records if r["way"] == "unshaped"]
    path = tmp_path / "builds.json"
    path.write_text(json.dumps(records + pilot), encoding="utf-8")
    assert score.main([str(path)]) == 0
    out = capsys.readouterr().out
    assert "full: success" in out
    assert "6 pilot records left out" in out
