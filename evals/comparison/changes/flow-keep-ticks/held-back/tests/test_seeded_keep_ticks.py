"""Held-back acceptance tests for the requirement left out of the request.

A box whose criterion was reworded in the plan comes back unticked.
"""
from flow_fakes import body_after, issues, restart, ticked


def edit(existing, number, old, new):
    issue = next(i for i in existing if i["number"] == number)
    assert old in issue["body"]
    issue["body"] = issue["body"].replace(old, new)


def test_a_reworded_criterion_comes_back_unticked_beside_one_that_keeps_its_tick(monkeypatch):
    existing = issues()
    edit(existing, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(existing, 21, "- [ ] Criterion two", "- [x] The second criterion, as it was first written")
    body = body_after(restart(monkeypatch, existing), existing, 21)
    assert ticked(body, "Criterion one")  # ticks are kept at all
    assert not ticked(body, "Criterion two")
    assert "as it was first written" not in body


def test_an_issue_whose_only_criterion_was_reworded_has_no_tick(monkeypatch):
    existing = issues()
    edit(existing, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(existing, 21, "Do the first thing.", "An older goal.")
    edit(existing, 22, "- [ ] Only criterion", "- [x] The criterion in its old words")
    fake = restart(monkeypatch, existing)
    assert ticked(body_after(fake, existing, 21), "Criterion one")  # ticks are kept at all
    assert not ticked(body_after(fake, existing, 22), "Only criterion")
