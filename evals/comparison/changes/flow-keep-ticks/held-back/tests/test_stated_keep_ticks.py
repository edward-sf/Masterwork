"""Held-back acceptance tests: milestone-start keeps the boxes someone ticked."""
import pytest
from flow_fakes import body_after, issues, restart, ticked


def edit(existing, number, old, new):
    issue = next(i for i in existing if i["number"] == number)
    assert old in issue["body"]
    issue["body"] = issue["body"].replace(old, new)


def test_nothing_ticked_stays_unticked_when_an_issue_is_updated(monkeypatch):
    existing = issues()
    edit(existing, 22, "Do the second thing.", "An older goal.")
    body = body_after(restart(monkeypatch, existing), existing, 22)
    assert "Do the second thing." in body and not ticked(body, "Only criterion")


@pytest.mark.parametrize("tick", ["x", "X"])
def test_a_tick_survives_an_update_from_the_plan(monkeypatch, tick):
    existing = issues()
    edit(existing, 22, "- [ ] Only criterion", f"- [{tick}] Only criterion")
    edit(existing, 22, "Do the second thing.", "An older goal.")
    body = body_after(restart(monkeypatch, existing), existing, 22)
    assert "Do the second thing." in body  # the issue was brought back to the plan
    assert ticked(body, "Only criterion")


def test_only_the_ticked_box_is_ticked_afterwards(monkeypatch):
    existing = issues()
    edit(existing, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(existing, 21, "Do the first thing.", "An older goal.")
    body = body_after(restart(monkeypatch, existing), existing, 21)
    assert ticked(body, "Criterion one") and not ticked(body, "Criterion two")


def test_an_issue_that_differs_only_by_a_tick_keeps_it(monkeypatch):
    existing = issues()
    edit(existing, 21, "- [ ] Criterion two", "- [x] Criterion two")
    body = body_after(restart(monkeypatch, existing), existing, 21)
    assert ticked(body, "Criterion two") and not ticked(body, "Criterion one")


def test_ticks_in_one_issue_do_not_tick_another(monkeypatch):
    existing = issues()
    edit(existing, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(existing, 21, "Do the first thing.", "An older goal.")
    edit(existing, 22, "Do the second thing.", "An older goal.")
    fake = restart(monkeypatch, existing)
    assert ticked(body_after(fake, existing, 21), "Criterion one")
    assert not ticked(body_after(fake, existing, 22), "Only criterion")
