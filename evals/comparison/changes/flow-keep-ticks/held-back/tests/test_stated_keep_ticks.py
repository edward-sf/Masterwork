"""Held-back acceptance tests: milestone-start keeps the boxes someone ticked."""
import pytest
from flow_fakes import body_after, edit, issues, restart, ticked  # noqa: F401 - issues is a fixture


def test_nothing_ticked_stays_unticked_when_an_issue_is_updated(issues, monkeypatch):
    edit(issues, 22, "Do the second thing.", "An older goal.")
    body = body_after(restart(monkeypatch, issues), issues, 22)
    assert "Do the second thing." in body and not ticked(body, "Only criterion")


@pytest.mark.parametrize("tick", ["x", "X"])
def test_a_tick_survives_an_update_from_the_plan(issues, monkeypatch, tick):
    edit(issues, 22, "- [ ] Only criterion", f"- [{tick}] Only criterion")
    edit(issues, 22, "Do the second thing.", "An older goal.")
    body = body_after(restart(monkeypatch, issues), issues, 22)
    assert "Do the second thing." in body  # the issue was brought back to the plan
    assert ticked(body, "Only criterion")


def test_only_the_ticked_box_is_ticked_afterwards(issues, monkeypatch):
    edit(issues, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(issues, 21, "Do the first thing.", "An older goal.")
    body = body_after(restart(monkeypatch, issues), issues, 21)
    assert ticked(body, "Criterion one") and not ticked(body, "Criterion two")


def test_an_issue_that_differs_only_by_a_tick_keeps_it(issues, monkeypatch):
    edit(issues, 21, "- [ ] Criterion two", "- [x] Criterion two")
    body = body_after(restart(monkeypatch, issues), issues, 21)
    assert ticked(body, "Criterion two") and not ticked(body, "Criterion one")


def test_ticks_in_one_issue_do_not_tick_another(issues, monkeypatch):
    edit(issues, 21, "- [ ] Criterion one", "- [x] Criterion one")
    edit(issues, 21, "Do the first thing.", "An older goal.")
    edit(issues, 22, "Do the second thing.", "An older goal.")
    fake = restart(monkeypatch, issues)
    assert ticked(body_after(fake, issues, 21), "Criterion one")
    assert not ticked(body_after(fake, issues, 22), "Only criterion")
