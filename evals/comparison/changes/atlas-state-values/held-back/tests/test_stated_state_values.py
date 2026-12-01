"""Held-back acceptance tests: a state with no values for an indicator fails validation."""
import pandas as pd
import pytest
from pnw_health import validate
from pnw_health.indicators import Indicator
from pnw_health.long import LONG_COLUMNS
from pnw_health.validate import DataValidationError, validate_display
from tests.helpers import pnw_fips


def indicator(id_: str, unit: str) -> Indicator:
    return Indicator.model_validate(
        {"id": id_, "label": id_, "unit": unit, "source": "acs", "source_field": "X",
         "moe_field": None, "ci_level": None, "year": 2024, "category": "Social & Economic",
         "direction": "higher_is_worse", "description": "d"}
    )


CATALOG = [indicator("pct", "percent"), indicator("usd", "dollars")]
ALASKA = "02"


def values_for(fips: list[str]) -> pd.DataFrame:
    rows = [{"fips": f, "indicator_id": ind.id, "year": 2024, "value": 50.0, "ci_low": None,
             "ci_high": None, "source": "acs"} for f in fips for ind in CATALOG]
    return pd.DataFrame(rows, columns=LONG_COLUMNS)


def without_alaska(values: pd.DataFrame, indicator_id: str = "pct") -> pd.DataFrame:
    return values[~((values.indicator_id == indicator_id) & values.fips.str.startswith(ALASKA))]


def problems(values: pd.DataFrame, counties: set[str]) -> list[str]:
    with pytest.raises(DataValidationError) as err:
        validate_display(values, counties, CATALOG)
    return err.value.problems


def test_a_state_with_no_rows_for_an_indicator_fails() -> None:
    fips = pnw_fips()
    found = problems(without_alaska(values_for(fips)), set(fips))
    assert "pct: no values for AK" in found
    assert not any(p.startswith("usd: no values") for p in found)


def test_a_state_with_only_empty_values_fails() -> None:
    fips = pnw_fips()
    values = values_for(fips)
    values.loc[(values.indicator_id == "usd") & values.fips.str.startswith("53"), "value"] = None
    assert "usd: no values for WA" in problems(values, set(fips))


def test_a_state_with_a_value_in_one_county_passes() -> None:
    fips = pnw_fips()
    values = values_for(fips)
    alaska = (values.indicator_id == "pct") & values.fips.str.startswith(ALASKA)
    keep = values[alaska].index[0]
    values.loc[alaska & (values.index != keep), "value"] = None
    assert validate.PARTIAL_STATES == {}
    validate_display(values, set(fips), CATALOG)


def test_the_exemptions_start_empty() -> None:
    assert validate.PARTIAL_STATES == {}


def test_an_exempt_state_may_have_no_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(validate.PARTIAL_STATES, "pct", frozenset({"AK"}))
    fips = pnw_fips()
    validate_display(without_alaska(values_for(fips)), set(fips), CATALOG)


def test_an_exemption_covers_only_its_own_indicator_and_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(validate.PARTIAL_STATES, "pct", frozenset({"AK"}))
    fips = pnw_fips()
    assert "usd: no values for AK" in problems(without_alaska(values_for(fips), "usd"), set(fips))
    values = values_for(fips)
    values = values[~((values.indicator_id == "pct") & values.fips.str.startswith("41"))]
    assert "pct: no values for OR" in problems(values, set(fips))


def test_an_exemption_for_an_unknown_indicator_is_a_problem(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(validate.PARTIAL_STATES, "nope", frozenset({"AK"}))
    fips = pnw_fips()
    assert any("nope" in p for p in problems(values_for(fips), set(fips)))
