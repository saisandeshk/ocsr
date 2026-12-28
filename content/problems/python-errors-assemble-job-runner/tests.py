import pytest
from _load import load_solution

_module = load_solution(__file__)
GaveUp = _module.GaveUp
retry = _module.retry


def answers(*list_of_them):
    """A function that gives these answers, one at each call,
    and raises those that are errors."""
    left = iter(list_of_them)

    def ask():
        ask.calls += 1
        answer = next(left)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    ask.calls = 0
    return ask


def test_a_success_at_once_does_not_wait():
    waits, ask = [], answers("data")
    assert (
        retry(ask, 5, TimeoutError, sleep=waits.append) == "data"
        and waits == []
        and ask.calls == 1
    )


def test_each_wait_is_twice_as_long():
    waits = []
    ask = answers(TimeoutError(), TimeoutError(), TimeoutError(), "data")
    assert retry(
        ask, 9, TimeoutError, wait=0.5, sleep=waits.append
    ) == "data" and waits == [0.5, 1.0, 2.0]


def test_after_the_last_try_it_gives_up_without_waiting():
    waits, last = [], TimeoutError("last")
    ask = answers(TimeoutError("first"), TimeoutError(), last, "too late")
    with pytest.raises(GaveUp) as problem:
        retry(ask, 3, TimeoutError, sleep=waits.append)
    assert waits == [1.0, 2.0] and ask.calls == 3
    assert problem.value.attempts == 3 and problem.value.__cause__ is last


def test_other_errors_come_out_at_once():
    waits, ask = [], answers(PermissionError("no"), "data")
    with pytest.raises(PermissionError):
        retry(ask, 5, TimeoutError, sleep=waits.append)
    assert waits == [] and ask.calls == 1


def test_several_kinds_of_errors():
    ask = answers(TimeoutError(), ConnectionResetError(), 7)
    assert retry(ask, 5, (TimeoutError, ConnectionError), sleep=lambda s: None) == 7


def test_a_result_that_looks_like_nothing():
    for nothing in (None, 0, "", []):
        ask = answers(nothing, "another")
        assert (
            retry(ask, 3, TimeoutError, sleep=lambda s: None) is nothing
            and ask.calls == 1
        )


def test_a_single_try():
    waits = []
    with pytest.raises(GaveUp) as problem:
        retry(answers(TimeoutError()), 1, TimeoutError, sleep=waits.append)
    assert problem.value.attempts == 1 and waits == []


def test_a_ctrl_c_is_not_repeated():
    ask = answers(KeyboardInterrupt(), "data")
    with pytest.raises(KeyboardInterrupt):
        retry(ask, 5, Exception, sleep=lambda s: None)
    assert ask.calls == 1


def test_no_tries_make_no_sense():
    for attempts in (0, -2):
        with pytest.raises(ValueError):
            retry(answers("data"), attempts, TimeoutError)
