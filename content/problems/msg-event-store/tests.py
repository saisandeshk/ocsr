import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Store, View, Event, Conflict = mod.Store, mod.View, mod.Event, mod.Conflict
balance, withdraw = mod.balance, mod.withdraw


def test_events_come_back_in_their_order():
    store = Store()
    assert store.read("x") == [] and store.everything(0) == []
    assert store.append("x", 0, [Event("in", 5)]) == 1
    assert store.append("y", 0, [Event("in", 7), Event("out", 2)]) == 2
    assert store.append("x", 1, [Event("out", 1)]) == 2
    assert store.read("x") == [Event("in", 5), Event("out", 1)]
    names = [(name, event.amount) for name, event in store.everything(1)]
    assert names == [("y", 7), ("y", 2), ("x", 1)] and store.everything(4) == []


def test_a_wrong_version_changes_nothing():
    store = Store()
    store.append("x", 0, [Event("in", 5)])
    for version in (0, 2):
        for events in ([Event("in", 1)], []):
            with pytest.raises(Conflict):
                store.append("x", version, events)
    assert store.read("x") == [Event("in", 5)] and len(store.everything(0)) == 1
    with pytest.raises(Conflict):
        store.append("new", 1, [Event("in", 1)])


def test_the_lists_belong_to_the_caller():
    store, events = Store(), [Event("in", 5)]
    store.append("x", 0, events)
    events.append(Event("in", 9))
    store.read("x").clear()
    store.everything(0).clear()
    assert store.read("x") == [Event("in", 5)] and len(store.everything(0)) == 1


def test_money_can_be_taken_out_to_the_last_cent():
    store = Store()
    store.append("x", 0, [Event("in", 100), Event("out", 30)])
    assert balance(store.read("x")) == 70 and balance([]) == 0
    assert withdraw(store, "x", 71) is False and len(store.read("x")) == 2
    assert withdraw(store, "x", 70) is True and balance(store.read("x")) == 0
    assert withdraw(store, "nobody", 1) is False and store.read("nobody") == []


class Busy(Store):
    """Somebody else always writes between the read and the first tries to append."""

    def __init__(self, others):
        super().__init__()
        self.others = others

    def append(self, account, version, events):
        if self.others:
            other = self.others.pop()
            super().append(account, len(self.read(account)), [other])
        return super().append(account, version, events)


def test_a_conflict_leads_to_a_new_decision():
    store = Busy([])
    store.append("x", 0, [Event("in", 100)])
    store.others = [Event("out", 10), Event("in", 1)]
    assert withdraw(store, "x", 80) is True
    assert balance(store.read("x")) == 11 and len(store.read("x")) == 4
    store.others = [Event("out", 11)]
    assert withdraw(store, "x", 5) is False
    assert balance(store.read("x")) == 0


def test_a_view_processes_each_event_once():
    store = Store()

    def count(value, account, event):
        value[account, event.kind] = value.get((account, event.kind), 0) + 1

    early = View(store, count)
    assert early.catch_up() == 0 and early.value == {}
    rng = random.Random(1)
    for _ in range(100):
        name = rng.choice("abc")
        store.append(name, len(store.read(name)), [Event(rng.choice(["in", "out"]), 1)])
        if rng.random() < 0.2:
            early.catch_up()
    early.catch_up()
    late = View(store, count)
    assert late.catch_up() == 100 and late.catch_up() == 0
    assert early.value == late.value and sum(late.value.values()) == 100


def test_a_view_that_stumbles_goes_on_at_the_same_place():
    store = Store()
    store.append("x", 0, [Event("in", n) for n in (1, 2, 3, 4)])
    broken = {3}

    def collect(value, account, event):
        if event.amount in broken:
            raise RuntimeError("the disk is full")
        value.setdefault(account, []).append(event.amount)

    view = View(store, collect)
    for _ in range(2):
        with pytest.raises(RuntimeError):
            view.catch_up()
        assert view.value == {"x": [1, 2]}
    broken.clear()
    assert view.catch_up() == 2 and view.value == {"x": [1, 2, 3, 4]}
