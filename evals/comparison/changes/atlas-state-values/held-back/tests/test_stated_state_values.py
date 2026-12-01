"""Held-back acceptance tests: a state with no values for an indicator fails validation."""
from pathlib import Path

import pytest
from pnw_health import validate
from state_values import harmonized, in_state, no_values, problems, save, two_indicators, values


def test_a_state_with_no_rows_for_an_indicator_fails(tmp_path: Path) -> None:
    paths = harmonized(tmp_path)
    first, _ = two_indicators(paths)
    frame = values(paths)
    save(paths, frame[~in_state(frame, first, "AK")])
    assert no_values(problems(tmp_path, paths)) == [f"{first}: no values for AK"]


def test_a_state_with_only_empty_values_fails(tmp_path: Path) -> None:
    paths = harmonized(tmp_path)
    _, second = two_indicators(paths)
    frame = values(paths)
    frame.loc[in_state(frame, second, "WA"), "value"] = None
    save(paths, frame)
    assert no_values(problems(tmp_path, paths)) == [f"{second}: no values for WA"]


def test_complete_data_and_a_state_with_one_value_both_pass(tmp_path: Path) -> None:
    paths = harmonized(tmp_path)
    assert validate.PARTIAL_STATES == {}
    assert no_values(problems(tmp_path, paths)) == []
    first, _ = two_indicators(paths)
    frame = values(paths)
    rows = frame[in_state(frame, first, "AK") & frame.value.notna()].index
    frame.loc[rows[1:], "value"] = None
    save(paths, frame)
    assert no_values(problems(tmp_path, paths)) == []


def test_the_exemptions_start_empty() -> None:
    assert validate.PARTIAL_STATES == {}


def test_an_exempt_state_may_have_no_values(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paths = harmonized(tmp_path)
    first, _ = two_indicators(paths)
    monkeypatch.setitem(validate.PARTIAL_STATES, first, frozenset({"AK"}))
    frame = values(paths)
    save(paths, frame[~in_state(frame, first, "AK")])
    assert no_values(problems(tmp_path, paths)) == []


def test_an_exemption_covers_only_its_own_indicator_and_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = harmonized(tmp_path)
    first, second = two_indicators(paths)
    monkeypatch.setitem(validate.PARTIAL_STATES, first, frozenset({"AK"}))
    frame = values(paths)
    save(paths, frame[~in_state(frame, second, "AK") & ~in_state(frame, first, "OR")])
    assert sorted(no_values(problems(tmp_path, paths))) == sorted(
        [f"{second}: no values for AK", f"{first}: no values for OR"]
    )


def test_an_exemption_for_an_unknown_indicator_is_a_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = harmonized(tmp_path)
    monkeypatch.setitem(validate.PARTIAL_STATES, "no_such_indicator", frozenset({"AK"}))
    assert any("no_such_indicator" in p for p in problems(tmp_path, paths))
