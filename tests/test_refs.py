import dataclasses

import pytest

from masterwork import refs
from masterwork.refs import Ref


def test_ref_parse():
    assert refs.parse("canon:DESIGN.md#palette") == Ref("canon", "DESIGN.md", "palette")


def test_ref_round_trip():
    assert str(refs.parse("package:visual/")) == "package:visual/"
    assert str(refs.parse("canon:DESIGN.md#palette")) == "canon:DESIGN.md#palette"


def test_ref_bad_kind():
    with pytest.raises(ValueError):
        refs.parse("web:http://x")


@pytest.mark.parametrize("text", ["", "canon", "canon:", "canon:#a", "canon:a.md#", "nokind.md"])
def test_ref_malformed(text):
    with pytest.raises(ValueError):
        refs.parse(text)


def test_restricted_references_are_gone():
    with pytest.raises(ValueError):
        refs.parse("restricted:x")


def test_ref_frozen():
    with pytest.raises(dataclasses.FrozenInstanceError):
        refs.parse("brief:BRIEF.md").kind = "canon"


def test_overlap_file_vs_section():
    assert refs.overlap(refs.parse("canon:DESIGN.md"), refs.parse("canon:DESIGN.md#palette"))


def test_no_overlap_different_sections():
    assert not refs.overlap(refs.parse("canon:DESIGN.md#a"), refs.parse("canon:DESIGN.md#b"))


def test_no_overlap_different_kind_or_path():
    assert not refs.overlap(refs.parse("canon:A.md"), refs.parse("package:A.md"))
    assert not refs.overlap(refs.parse("canon:A.md"), refs.parse("canon:B.md"))
