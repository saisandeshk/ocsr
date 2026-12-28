import inspect
import time

from _load import load_solution

mod = load_solution(__file__)
total, enough_calls, seconds_per_call = (
    mod.total,
    mod.enough_calls,
    mod.seconds_per_call,
)


class Lab:
    """A clock that moves only when somebody works,
    and that counts how often it is read.
    A tick is 1/1024 of a second, so that all times are exact."""

    def __init__(self):
        self.now = self.reads = self.calls = 0
        self.extra = {}

    def clock(self):
        self.reads += 1
        return self.now / 1024

    def work(self, ticks):
        self.calls += 1
        self.now += ticks + self.extra.get(self.calls, 0)


def test_all_calls_are_timed_together():
    lab = Lab()
    assert total(lambda: lab.work(3), 7, lab.clock) == 21 / 1024
    assert lab.calls == 7 and lab.reads == 2


def test_the_first_number_that_takes_long_enough():
    for ticks, least, want in (
        (3, 3, 1),
        (3, 4, 2),
        (3, 31, 20),
        (1, 50, 50),
        (1, 51, 100),
        (1, 1500, 2000),
    ):
        lab = Lab()
        assert enough_calls(lambda: lab.work(ticks), lab.clock, least / 1024) == want


def test_no_number_is_tried_twice_or_left_out():
    lab = Lab()
    enough_calls(lambda: lab.work(1), lab.clock, 90 / 1024)
    assert lab.calls == 1 + 2 + 5 + 10 + 20 + 50 + 100


def test_the_smallest_time_wins():
    lab = Lab()
    # Two calls are needed, tried with 1 and 2 calls.
    # Then three times two calls, the first and the last disturbed.
    lab.extra = {4: 50, 9: 20}
    assert (
        seconds_per_call(lambda: lab.work(10), lab.clock, least=15 / 1024, repeats=3)
        == 10 / 1024
    )
    assert lab.calls == 1 + 2 + 3 * 2


def test_the_attempts_do_not_count_as_measurements():
    lab = Lab()
    # The attempt with two calls is quick, every measurement after it is slower.
    lab.extra = {n: 10 for n in range(4, 50)}
    assert (
        seconds_per_call(lambda: lab.work(10), lab.clock, least=20 / 1024, repeats=2)
        == 20 / 1024
    )


def test_the_time_is_that_of_one_call():
    lab = Lab()
    assert (
        seconds_per_call(lambda: lab.work(2), lab.clock, least=100 / 1024, repeats=1)
        == 2 / 1024
    )


def test_it_measures_real_functions_with_the_usual_clock():
    assert (
        inspect.signature(seconds_per_call).parameters["clock"].default
        is time.perf_counter
    )
    numbers = list(range(2000))
    slow = seconds_per_call(lambda: [x * x for x in numbers], least=0.002, repeats=3)
    fast = seconds_per_call(lambda: None, least=0.002, repeats=3)
    assert 0 < fast < slow / 20
