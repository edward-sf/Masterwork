"""Held-back acceptance tests: the .env file may use an export prefix and # comments."""
from pathlib import Path

import pytest
from dotenv_command import fetch


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("CENSUS_API_KEY=abc\n", "abc"),
        ('CENSUS_API_KEY="abc"\n', "abc"),
        ("export CENSUS_API_KEY=abc\n", "abc"),
        ("export   CENSUS_API_KEY=abc\n", "abc"),
        ("export CENSUS_API_KEY='abc'\n", "abc"),
        ("CENSUS_API_KEY=abc # my key\n", "abc"),
        ("CENSUS_API_KEY='abc' # my key\n", "abc"),
        ("# the key for the Census API\nexport CENSUS_API_KEY=abc # my key\n", "abc"),
        ("# CENSUS_API_KEY=old\nCENSUS_API_KEY=new\n", "new"),
    ],
)
def test_the_key_in_the_file_is_the_key_that_is_sent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, expected: str
) -> None:
    code, keys, output = fetch(tmp_path, monkeypatch, text)
    assert code == 0, output
    assert keys == [expected]


@pytest.mark.parametrize(
    "text", ["# CENSUS_API_KEY=abc\n", "CENSUS_API_KEY= # fill this in\n", "OTHER=1 # CENSUS_API_KEY=abc\n"]
)
def test_a_file_with_no_key_is_a_missing_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str
) -> None:
    code, keys, output = fetch(tmp_path, monkeypatch, text)
    assert code == 1 and "CENSUS_API_KEY" in output
    assert keys == []


def test_the_environment_still_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, keys, output = fetch(
        tmp_path, monkeypatch, "export CENSUS_API_KEY=from-file # note\n", environment="from-environment"
    )
    assert code == 0, output
    assert keys == ["from-environment"]
