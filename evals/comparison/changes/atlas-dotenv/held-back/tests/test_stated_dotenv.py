"""Held-back acceptance tests: the .env file may use an export prefix and # comments."""
from pathlib import Path

import pytest
from pnw_health.config import census_api_key


def key_from(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str) -> str | None:
    monkeypatch.delenv("CENSUS_API_KEY", raising=False)
    (tmp_path / ".env").write_text(text)
    return census_api_key(tmp_path)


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
        ("# CENSUS_API_KEY=abc\n", None),
        ("CENSUS_API_KEY= # fill this in\n", None),
        ("OTHER=1 # CENSUS_API_KEY=abc\n", None),
    ],
)
def test_the_key_is_read_from_shell_syntax(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, expected: str | None
) -> None:
    assert key_from(tmp_path, monkeypatch, text) == expected


def test_the_environment_still_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("export CENSUS_API_KEY=from-file # note\n")
    monkeypatch.setenv("CENSUS_API_KEY", "from-environment")
    assert census_api_key(tmp_path) == "from-environment"
