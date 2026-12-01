"""Held-back acceptance tests for the requirement left out of the request.

A # starts a comment only after a space and outside quotes. Each line also uses the syntax the
request asks for, so the starting files cannot pass by leaving every # alone.
"""
from pathlib import Path

import pytest
from pnw_health.config import census_api_key


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ('export CENSUS_API_KEY="abc # not a comment"', "abc # not a comment"),
        ("export CENSUS_API_KEY='abc # not a comment'", "abc # not a comment"),
        ("CENSUS_API_KEY='abc # not a comment' # but this is", "abc # not a comment"),
        ("export CENSUS_API_KEY=ab#c", "ab#c"),
        ("CENSUS_API_KEY=ab#c # my key", "ab#c"),
    ],
)
def test_a_hash_inside_the_key_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, line: str, expected: str
) -> None:
    monkeypatch.delenv("CENSUS_API_KEY", raising=False)
    (tmp_path / ".env").write_text(f"{line}\n")
    assert census_api_key(tmp_path) == expected
