import time
from dataclasses import dataclass

import pytest

from _load import load_solution

mod = load_solution(__file__)
Injector, Unsolvable = mod.Injector, mod.Unsolvable


class Clock:
    made = 0

    def __init__(self):
        type(self).made += 1


class Store:
    pass


class DiskStore(Store):
    def __init__(self, clock: Clock, size: int = 7):
        self.clock, self.size = clock, size


@dataclass
class Shop:
    store: Store
    clock: "Clock"


class Left:
    def __init__(self, right: "Right"): ...


class Right:
    def __init__(self, middle: "Middle"): ...


class Middle:
    def __init__(self, clock: Clock, left: "Left"): ...


def test_everything_that_is_needed_is_made():
    app = Injector()
    app.bind(Shop)
    app.bind(Store, DiskStore)
    app.bind(Clock)
    shop = app.get(Shop)
    assert type(shop) is Shop and type(shop.store) is DiskStore and shop.store.size == 7


def test_everybody_gets_the_same_object():
    app = Injector()
    for wanted, maker in ((Shop, None), (Store, DiskStore), (Clock, None)):
        app.bind(wanted, maker)
    before = Clock.made
    shop = app.get(Shop)
    assert shop.clock is shop.store.clock is app.get(Clock) and app.get(Shop) is shop
    assert Clock.made == before + 1
    other = Injector()
    other.bind(Clock)
    assert other.get(Clock) is not shop.clock


def test_a_function_can_be_a_maker():
    clock = Clock()

    def store(clock: Clock) -> Store:
        return DiskStore(clock, 99)

    app = Injector()
    app.bind(Store, store)
    app.bind(Clock, lambda: clock)
    assert app.get(Store).size == 99 and app.get(Store).clock is clock


def test_a_default_gives_way_to_what_is_bound():
    app = Injector()
    app.bind(DiskStore)
    app.bind(Clock)
    app.bind(int, lambda: 12)
    assert app.get(DiskStore).size == 12


def test_something_is_missing_far_below():
    app = Injector()
    app.bind(Shop)
    app.bind(Store, DiskStore)
    for ask in (app.check, lambda: app.get(Shop)):
        with pytest.raises(Unsolvable) as caught:
            ask()
        assert caught.value.reason == "missing"
        assert caught.value.path == [Shop, Store, Clock]
    with pytest.raises(Unsolvable) as caught:
        app.get(Left)
    assert caught.value.path == [Left]


def test_a_class_is_not_made_without_being_asked():
    app = Injector()
    app.bind(DiskStore)
    with pytest.raises(Unsolvable):
        app.get(DiskStore)


def test_a_circle_is_shown_with_its_path():
    app = Injector()
    app.bind(Clock)
    app.bind(Left)
    app.bind(Right)
    app.bind(Middle)
    before = Clock.made
    for ask in (app.check, lambda: app.get(Left)):
        with pytest.raises(Unsolvable) as caught:
            ask()
        assert caught.value.reason == "circle"
        assert caught.value.path == [Left, Right, Middle, Left]
    assert Clock.made == before


def test_a_circle_further_down():
    class Door:
        def __init__(self, right: Right): ...

    app = Injector()
    for wanted in (Door, Clock, Left, Right, Middle):
        app.bind(wanted)
    with pytest.raises(Unsolvable) as caught:
        app.get(Door)
    assert caught.value.path == [Door, Right, Middle, Left, Right]


def test_the_check_makes_nothing():
    app = Injector()
    app.bind(Clock)
    app.bind(Store, DiskStore)
    app.bind(Shop)
    before = Clock.made
    assert app.check() is None and Clock.made == before


def test_many_ways_to_the_same_thing_are_not_walked_again_and_again():
    app, below = Injector(), Clock
    app.bind(Clock)
    for i in range(40):

        def __init__(self, a, b): ...

        __init__.__annotations__ = {"a": below, "b": below}
        below = type(f"Layer{i}", (), {"__init__": __init__})
        app.bind(below)
    began = time.thread_time()
    app.check()
    assert type(app.get(below)) is below
    assert time.thread_time() - began < 0.5
