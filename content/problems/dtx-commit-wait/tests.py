import random

from _load import load_solution

Store = load_solution(__file__).Store


class World:
    def __init__(self, time=1000):
        self.time = time


class Clock:
    """The clock of the page. It ends a wait that never comes to an end."""

    def __init__(self, world, wrong, error):
        assert abs(wrong) <= error
        self.world, self.wrong, self.error, self.slept = world, wrong, error, 0

    def now(self):
        shown = self.world.time + self.wrong
        return shown - self.error, shown + self.error

    def sleep(self):
        self.slept += 1
        assert self.slept < 10**5, "it waits for ever"
        self.world.time += 1


def test_a_value_is_there_from_its_time_on():
    store = Store(Clock(World(), 0, 0))
    time = store.write("x", "a")
    assert time == 1000
    assert store.read("x", time) == "a" and store.read("x", time + 5) == "a"
    assert store.read("x", time - 1) is None and store.read("y", time) is None


def test_the_time_of_a_write_is_the_latest_that_it_can_be():
    for wrong in (-7, 0, 3, 7):
        assert Store(Clock(World(), wrong, 7)).write("x", 1) == 1000 + wrong + 7


def test_when_a_write_returns_its_time_is_surely_past():
    for wrong in (-7, 0, 7):
        world = World()
        clock = Clock(world, wrong, 7)
        time = Store(clock).write("x", 1)
        assert world.time > time and clock.now()[0] == time + 1
        # Twice the error, and one tick more.
        assert clock.slept == 15


def test_an_old_version_stays_readable():
    store = Store(Clock(World(), 2, 3))
    times = [store.write("x", value) for value in "abc"]
    assert times == sorted(set(times))
    assert [store.read("x", t) for t in times] == ["a", "b", "c"]
    assert [store.read("x", t - 1) for t in times] == [None, "a", "b"]


def test_a_second_write_waits_no_longer_than_the_first():
    world = World()
    store = Store(Clock(world, 0, 4))
    store.write("x", 1)
    middle = world.time
    store.write("y", 2)
    assert middle - 1000 == world.time - middle == 9


def test_what_happens_later_gets_a_later_time_on_any_machine():
    rng = random.Random(0)
    for error in (0, 1, 10, 60):
        world = World()
        stores = [Store(Clock(world, w, error)) for w in (-error, 0, error)]
        times = [rng.choice(stores).write("x", i) for i in range(40)]
        assert all(a < b for a, b in zip(times, times[1:]))


def test_a_look_at_all_machines_never_shows_only_the_later_write():
    # The boss is taken off the list first, and then the photo is put up.
    for late, early in ((-9, 9), (9, -9), (0, 5)):
        world = World()
        album, photos = Store(Clock(world, late, 9)), Store(Clock(world, early, 9))
        album.write("boss", "may look")
        album.write("boss", "may not")
        photos.write("party", "photo")
        for time in range(990, world.time + 20):
            if photos.read("party", time) == "photo":
                assert album.read("boss", time) == "may not"


def test_a_look_into_the_future_waits():
    world = World()
    clock = Clock(world, 0, 2)
    store = Store(clock)
    store.write("x", "a")
    ahead = world.time + 50
    assert store.read("x", ahead) == "a"
    assert clock.now()[0] == ahead + 1


def test_what_was_read_once_stays_the_answer():
    world = World()
    store, ahead = Store(Clock(world, -3, 5)), 1100
    store.write("x", "a")
    assert store.read("x", ahead) == "a"
    assert store.write("x", "b") > ahead
    assert store.read("x", ahead) == "a"


def test_a_look_at_the_past_does_not_wait():
    clock = Clock(World(), 0, 5)
    store = Store(clock)
    time = store.write("x", "a")
    before = clock.slept
    assert store.read("x", time) == "a" and store.read("x", 3) is None
    assert clock.slept == before
