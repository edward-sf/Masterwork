"""The suite builds a costly run state once and gives each test a fresh copy of it (conftest.reuse_state).

mw records where a run's repository is and refuses a run whose repository moved, so a copy goes back into the
folder the state was built in, from the kept state, before every test. A test must still get exactly the state
as built, with nothing left from an earlier test, and a state that names its own folder in a file stops the
build. A copied state is driven on to finishing by
test_closing.test_finishing_after_production_copies_exactly_the_approved_drafts.
"""
from __future__ import annotations

import pytest

from conftest import holds_own_path, make_feature_pkg, run_mw


def test_each_use_starts_from_the_state_as_built(reuse_state):
    count = []

    def build(root):
        count.append(1)
        (root / "made.txt").write_text("x\n")

    first = reuse_state("probe-reset", build)
    (first / "made.txt").write_text("changed by a test\n")
    (first / "extra.txt").write_text("left by a test\n")
    again = reuse_state("probe-reset", build)
    assert again == first and count == [1]
    assert (again / "made.txt").read_text() == "x\n" and not (again / "extra.txt").exists()


def test_a_state_is_built_once_and_each_copy_is_separate(reuse_state, tmp_path_factory):
    count = []

    def build(root):
        count.append(1)
        (root / "f.txt").write_text("a\n")

    one = reuse_state("probe-once", build, tmp_path_factory.mktemp("one"))
    two = reuse_state("probe-once", build, tmp_path_factory.mktemp("two"))
    assert count == [1] and one != two
    (one / "f.txt").write_text("changed by one copy\n")
    assert (two / "f.txt").read_text() == "a\n"


def test_a_file_holding_the_build_folder_is_found(tmp_path):
    (tmp_path / "ok.txt").write_text("nothing here\n")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "bad.json").write_text('{"root": "%s"}' % tmp_path)
    assert holds_own_path(tmp_path) == ["sub/bad.json"]


def test_a_state_holding_its_own_folder_stops_the_build(reuse_state):
    with pytest.raises(AssertionError, match="holds the folder it was built in"):
        reuse_state("probe-leaky", lambda root: (root / "leak.txt").write_text(str(root)))


def test_a_feature_package_built_anywhere_matches_the_fixture(feature_pkg, tmp_path_factory):
    other = tmp_path_factory.mktemp("elsewhere")
    make_feature_pkg(other)
    names = sorted(p.relative_to(other).as_posix() for p in other.rglob("*") if ".git/" not in p.as_posix() + "/"
                   and p.is_file())
    assert names == sorted(p.relative_to(feature_pkg).as_posix() for p in feature_pkg.rglob("*")
                           if ".git/" not in p.as_posix() + "/" and p.is_file())
    assert run_mw(other, "package", "status", "export-csv")[0] == 0
