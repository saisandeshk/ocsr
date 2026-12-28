import time

import pytest
from _load import load_solution

timed = load_solution(__file__).timed


def test_the_result_and_the_seconds():
    result, seconds = timed(lambda a, b: a + b)(2, 3)
    assert result == 5 and type(seconds) is float and 0 <= seconds < 1


def test_a_wait_can_be_seen_in_the_seconds():
    _, seconds = timed(time.sleep)(0.05)
    assert 0.05 <= seconds < 1


def test_arguments_by_name_are_handed_on():
    assert timed(sorted)([2, 3, 1], reverse=True)[0] == [3, 2, 1]


def test_a_function_that_returns_nothing():
    result, seconds = timed(lambda: None)()
    assert result is None and seconds >= 0


def test_the_name_and_the_description_stay():
    @timed
    def load():
        """Reads a file."""

    assert load.__name__ == "load" and load.__doc__ == "Reads a file."


def test_nothing_runs_before_it_is_called():
    calls = []
    new = timed(lambda: calls.append(1))
    assert calls == []
    new()
    new()
    assert calls == [1, 1]


def test_every_call_is_measured_by_itself():
    wait = timed(time.sleep)
    slow, quick = wait(0.05)[1], wait(0)[1]
    assert quick < slow


def test_the_time_of_day_may_jump(monkeypatch):
    # Somebody sets the clock back by an hour while the function runs.
    hours = iter([7200.0, 3600.0])
    monkeypatch.setattr(time, "time", lambda: next(hours, 0.0))
    assert timed(lambda: 1)()[1] >= 0


def test_an_error_comes_out_as_it_is():
    with pytest.raises(ZeroDivisionError):
        timed(lambda: 1 / 0)()
