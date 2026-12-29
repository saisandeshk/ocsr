import copy
import random
from contextlib import contextmanager

import pytest

from _load import load_solution

mod = load_solution(__file__)
place, relay, receive, Crash = mod.place, mod.relay, mod.receive, mod.Crash


class Power:
    """After so many steps, the program dies."""

    def __init__(self, left=10**9):
        self.left = left

    def step(self):
        self.left -= 1
        if self.left < 0:
            raise Crash


class Database:
    def __init__(self, power, **tables):
        self.power, self.tables, self.open, self.commits = power, tables, False, 0

    @contextmanager
    def transaction(self):
        self.power.step()
        assert not self.open, "one transaction inside another"
        tables, self.open = copy.deepcopy(self.tables), True
        try:
            yield tables
            self.power.step()
            self.tables = tables
            self.commits += 1
        finally:
            self.open = False
        self.power.step()

    def look(self, name):
        return copy.deepcopy(self.tables[name])


def world(power=None):
    power = power or Power()
    shop = Database(power, orders={}, outbox={})
    warehouse = Database(power, stock={"tea": 1000, "rice": 1000}, seen={})
    return power, shop, warehouse


def test_an_order_and_its_message_are_stored_together():
    _, shop, _ = world()
    place(shop, 7, "tea", 3)
    place(shop, 5, "rice", 2)
    assert (
        shop.tables["orders"]
        == shop.tables["outbox"]
        == {7: ("tea", 3), 5: ("rice", 2)}
    )
    assert shop.commits == 2


def test_the_same_order_twice_is_one_order():
    _, shop, _ = world()
    place(shop, 7, "tea", 3)
    relay(shop, lambda *_: None)
    place(shop, 7, "tea", 3)
    assert shop.tables == {"orders": {7: ("tea", 3)}, "outbox": {}}


def test_messages_go_out_in_order_and_then_leave():
    _, shop, _ = world()
    for number in (3, 1, 2):
        place(shop, number, "tea", number)
    sent = []

    def send(number, message):
        assert not shop.open, "nothing may be held open while a message is sent"
        assert number in shop.tables["outbox"]
        assert all(n not in shop.tables["outbox"] for n, _ in sent)
        sent.append((number, message))

    relay(shop, send)
    assert sent == [(3, ("tea", 3)), (1, ("tea", 1)), (2, ("tea", 2))]
    assert shop.tables["outbox"] == {} and len(shop.tables["orders"]) == 3


def test_a_message_that_did_not_get_through_stays():
    _, shop, _ = world()
    for number in (1, 2, 3):
        place(shop, number, "tea", 1)

    def send(number, message):
        if number == 2:
            raise Crash

    with pytest.raises(Crash):
        relay(shop, send)
    assert list(shop.tables["outbox"]) == [2, 3]


def test_a_message_counts_once():
    _, _, warehouse = world()
    for number, count in ((4, 10), (4, 10), (9, 1), (4, 10)):
        receive(warehouse, number, ("tea", count))
    assert warehouse.tables["stock"] == {"tea": 989, "rice": 1000}
    assert set(warehouse.tables["seen"]) == {4, 9}


def carrier(power, warehouse):
    """A way to the warehouse that can break before and after the message arrives."""
    sent = []

    def send(number, message):
        power.step()
        sent.append(number)
        receive(warehouse, number, message)
        power.step()

    return sent, send


def test_a_crash_at_every_single_step():
    for steps in range(40):
        power, shop, warehouse = world()
        for order in [(1, "tea", 5), (2, "rice", 7), (3, "tea", 11)]:
            power.left = steps % 4
            try:
                place(shop, *order)
            except Crash:
                assert shop.tables["orders"] == shop.tables["outbox"]
            power.left = 10**9
            place(shop, *order)
        sent, send = carrier(power, warehouse)
        power.left = steps
        try:
            relay(shop, send)
        except Crash:
            power.left = 10**9
            relay(shop, send)
        assert warehouse.tables["stock"] == {"tea": 984, "rice": 993}
        assert shop.tables["outbox"] == {} and len(shop.tables["orders"]) == 3
        assert len(sent) in (3, 4)


def test_a_day_full_of_crashes():
    rng = random.Random(1)
    for _ in range(20):
        power, shop, warehouse = world()
        orders = [
            (n, rng.choice(["tea", "rice"]), rng.randint(1, 9)) for n in range(20)
        ]
        (sent, send), crashes = carrier(power, warehouse), 0
        jobs = [lambda o=o: place(shop, *o) for o in orders] + [
            lambda: relay(shop, send)
        ]
        while jobs:
            power.left = rng.randrange(25)
            try:
                jobs[0]()
                jobs.pop(0)
            except Crash:
                crashes += 1
                assert crashes < 5000, "it never comes to an end"
        for item in ("tea", "rice"):
            gone = sum(c for _, i, c in orders if i == item)
            assert warehouse.tables["stock"][item] == 1000 - gone
        assert crashes > 0 and len(sent) <= 20 + crashes
        # The first arrival of each message is in the order of the shop.
        assert list(dict.fromkeys(sent)) == list(range(20))
