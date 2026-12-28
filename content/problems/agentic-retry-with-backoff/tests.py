import random

import pytest

from _load import load_solution

retry = load_solution(__file__).retry


class Nearly1(random.Random):
    """Chance at its upper end: every draw is as large as possible."""

    def random(self):
        return 1 - 2**-53


class Script:
    """Work that fails or answers as it is written down,
    and a sleep that notes how long."""

    def __init__(self, *answers):
        self.answers, self.calls, self.waits = answers, 0, []

    def __call__(self):
        answer = self.answers[min(self.calls, len(self.answers) - 1)]
        self.calls += 1
        if isinstance(answer, Exception):
            raise answer
        return answer

    def run(self, tries=5, base=1.0, cap=60.0, rng=None):
        return retry(self, tries, base, cap, self.waits.append, rng or random.Random(0))


def test_work_that_succeeds_is_called_once():
    script = Script("done")
    assert script.run() == "done" and script.calls == 1 and script.waits == []


def test_it_tries_again_until_it_succeeds():
    script = Script(ConnectionError(), TimeoutError(), ConnectionResetError(), None)
    assert script.run() is None and script.calls == 4 and len(script.waits) == 3


def test_it_gives_up_and_passes_on_the_last_error():
    last = TimeoutError("the third")
    script = Script(
        ConnectionError("the first"), ConnectionError("the second"), last, "too late"
    )
    with pytest.raises(TimeoutError) as caught:
        script.run(tries=3)
    assert caught.value is last and script.calls == 3
    assert len(script.waits) == 2, "after the last try, there is nothing to wait for"


def test_a_single_try_never_waits():
    script = Script(ConnectionError())
    with pytest.raises(ConnectionError):
        script.run(tries=1)
    assert script.calls == 1 and script.waits == []


def test_other_errors_are_passed_on_at_once():
    script = Script(ConnectionError(), ValueError("a wrong argument"), "never")
    with pytest.raises(ValueError):
        script.run()
    assert script.calls == 2 and len(script.waits) == 1


def test_the_limit_doubles_up_to_the_cap():
    script = Script(ConnectionError())
    with pytest.raises(ConnectionError):
        script.run(tries=8, base=0.5, cap=10, rng=Nearly1())
    assert script.waits == pytest.approx([0.5, 1, 2, 4, 8, 10, 10])


def test_the_waits_are_spread_over_the_whole_range():
    script, rng = Script(ConnectionError()), random.Random(1)
    for _ in range(2000):
        script.calls = 0
        with pytest.raises(ConnectionError):
            script.run(tries=2, base=3.0, rng=rng)
    tenths = [0] * 10
    for wait in script.waits:
        assert 0 <= wait <= 3
        tenths[min(9, int(wait / 0.3))] += 1
    assert min(tenths) > 130 and max(tenths) < 270, (
        f"waits in each tenth of the range: {tenths}"
    )
