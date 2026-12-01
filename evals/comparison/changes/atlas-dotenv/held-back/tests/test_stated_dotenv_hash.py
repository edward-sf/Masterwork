"""Held-back acceptance tests for a requirement the request states.

It was left out of the request at first. Nothing is left out of this change now.

A # starts a comment only after a space and outside quotes. Each line also uses the syntax the
request asks for, so the starting files cannot pass by leaving every # alone.
"""
from pathlib import Path

import pytest
from dotenv_command import fetch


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
    code, keys, output = fetch(tmp_path, monkeypatch, f"{line}\n")
    assert code == 0, output
    assert keys == [expected]
