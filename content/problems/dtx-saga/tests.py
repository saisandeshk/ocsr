import pytest

from _load import load_solution

mod = load_solution(__file__)
run_saga, Refused = mod.run_saga, mod.Refused


class Crash(Exception):
    """The machine falls over."""


class Trip:
    """Services that note each call. One may refuse, and one call may crash."""

    def __init__(self, names="abcd", refuses=None, crash_at=None, late=False):
        self.calls, self.booked = [], set()
        self.refuses, self.crash_at, self.late = refuses, crash_at, late
        self.steps = [(n, self.act("do", n), self.act("undo", n)) for n in names]

    def act(self, what, name):
        def call():
            self.calls.append(f"{what} {name}")
            crash = len(self.calls) - 1 == self.crash_at
            if crash and not self.late:
                raise Crash
            if what == "do" and name == self.refuses:
                raise Refused
            (self.booked.add if what == "do" else self.booked.discard)(name)
            if crash:
                raise Crash

        return call


def test_all_steps_are_done_in_their_order():
    trip, log = Trip(), []
    assert run_saga(trip.steps, log) is True
    assert trip.calls == ["do a", "do b", "do c", "do d"]
    assert log == [("done", n) for n in "abcd"]


def test_a_refusal_takes_back_what_was_done_backwards():
    trip, log = Trip(refuses="c"), []
    assert run_saga(trip.steps, log) is False
    assert trip.calls == ["do a", "do b", "do c", "undo b", "undo a"]
    assert log == [
        ("done", "a"),
        ("done", "b"),
        ("refused", "c"),
        ("undone", "b"),
        ("undone", "a"),
    ]


def test_if_the_first_step_refuses_nothing_is_taken_back():
    trip, log = Trip(refuses="a"), []
    assert run_saga(trip.steps, log) is False
    assert trip.calls == ["do a"] and log == [("refused", "a")]
    assert run_saga([], []) is True


def test_a_crash_is_no_refusal_and_goes_through():
    trip, log = Trip(crash_at=1), []
    with pytest.raises(Crash):
        run_saga(trip.steps, log)
    assert trip.calls == ["do a", "do b"] and log == [("done", "a")]


def test_the_next_run_goes_on_where_the_log_ends():
    trip, log = Trip(), [("done", "a"), ("done", "b")]
    assert run_saga(trip.steps, log) is True
    assert trip.calls == ["do c", "do d"]
    assert log == [("done", n) for n in "abcd"]


def test_a_crash_on_the_way_back_goes_on_backwards():
    trip = Trip()
    log = [("done", "a"), ("done", "b"), ("refused", "c"), ("undone", "b")]
    assert run_saga(trip.steps, log) is False
    assert trip.calls == ["undo a"] and log[-1] == ("undone", "a")


def test_a_refusal_in_the_log_is_not_asked_again():
    # The hotel may have a room by now, but the trip was given up.
    trip, log = Trip(), [("done", "a"), ("refused", "b")]
    assert run_saga(trip.steps, log) is False
    assert trip.calls == ["undo a"] and not trip.booked


def test_a_finished_saga_does_nothing_more():
    for refuses in (None, "d"):
        trip, log = Trip(refuses=refuses), []
        first = run_saga(trip.steps, log)
        calls, entries = len(trip.calls), list(log)
        assert run_saga(trip.steps, log) is first
        assert len(trip.calls) == calls and log == entries


def test_a_crash_at_any_moment_leaves_all_or_nothing():
    for refuses in (None, "a", "b", "d"):
        for late in (False, True):
            for crash_at in range(9):
                trip, log = Trip("abcd", refuses, crash_at, late), []
                try:
                    result = run_saga(trip.steps, log)
                except Crash:
                    result = run_saga(trip.steps, log)
                assert result is (refuses is None)
                assert trip.booked == (set() if refuses else set("abcd"))
                # At most the call that crashed is made a second time.
                assert len(trip.calls) - len(set(trip.calls)) <= 1
