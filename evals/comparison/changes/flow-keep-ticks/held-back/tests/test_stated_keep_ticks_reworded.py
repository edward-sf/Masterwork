"""Held-back acceptance tests for a requirement the request states.

It was left out of the request at first. Nothing is left out of this change now.

A box whose criterion was reworded in the plan comes back unticked.
"""
from flow_fakes import body_after, edit, issues, restart, ticked  # noqa: F401 - issues is a fixture


def test_a_reworded_criterion_comes_back_unticked_beside_one_that_keeps_its_tick(issues, monkeypatch):
    edit(issues, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(issues, 21, "- [ ] Criterion two", "- [x] The second criterion, as it was first written")
    body = body_after(restart(monkeypatch, issues), issues, 21)
    assert ticked(body, "Criterion one")  # ticks are kept at all
    assert not ticked(body, "Criterion two")
    assert "as it was first written" not in body


def test_an_issue_whose_only_criterion_was_reworded_has_no_tick(issues, monkeypatch):
    edit(issues, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(issues, 21, "Do the first thing.", "An older goal.")
    edit(issues, 22, "- [ ] Only criterion", "- [x] The criterion in its old words")
    fake = restart(monkeypatch, issues)
    assert ticked(body_after(fake, issues, 21), "Criterion one")  # ticks are kept at all
    assert not ticked(body_after(fake, issues, 22), "Only criterion")
