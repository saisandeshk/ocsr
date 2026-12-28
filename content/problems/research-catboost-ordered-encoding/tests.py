import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
leave_one_out, ordered = mod.leave_one_out, mod.ordered


def test_the_mean_of_the_others():
    got = leave_one_out(
        ["a", "b", "a", "a", "b"], np.array([1.0, 10.0, 2.0, 6.0, 20.0])
    )
    assert got == pytest.approx([4, 20, 3.5, 1.5, 10])


def test_a_row_without_others_gets_the_mean_of_all():
    assert leave_one_out(["a", "b", "b"], np.array([9.0, 0.0, 3.0])) == pytest.approx(
        [4, 3, 0]
    )


def test_the_others_give_the_answer_away():
    y = np.random.default_rng(1).integers(0, 2, 500).astype(float)
    assert np.corrcoef(leave_one_out(["x"] * 500, y), y)[0, 1] == pytest.approx(-1)


def test_only_earlier_rows_count():
    got = ordered(["a", "a", "b", "a"], np.array([4.0, 8.0, 100.0, 0.0]), 1.0, 2.0)
    assert got == pytest.approx([1, (4 + 2) / 3, 1, (12 + 2) / 4])


def test_nothing_that_comes_later_changes_a_number():
    rng = np.random.default_rng(2)
    cats, y = rng.integers(0, 5, 60).tolist(), rng.normal(size=60)
    other = y.copy()
    other[30:] = 99
    assert ordered(cats, y, 0.0, 1.0)[:31] == pytest.approx(
        ordered(cats, other, 0.0, 1.0)[:31]
    )


def test_the_order_does_not_give_the_answer_away():
    y = np.random.default_rng(3).integers(0, 2, 5000).astype(float)
    assert abs(np.corrcoef(ordered(["x"] * 5000, y, 0.5, 1.0), y)[0, 1]) < 0.04


def test_a_strong_guess_moves_slowly():
    y = np.ones(10)
    weak, strong = ordered(["c"] * 10, y, 0.0, 0.1), ordered(["c"] * 10, y, 0.0, 100.0)
    assert weak[1] > 0.9 and strong[9] < 0.1 and weak[0] == strong[0] == 0


def test_many_rows_are_quick():
    rng = np.random.default_rng(4)
    cats, y = rng.integers(0, 1000, 200_000).tolist(), rng.normal(size=200_000)
    start = time.thread_time()
    leave_one_out(cats, y)
    ordered(cats, y, 0.0, 1.0)
    assert time.thread_time() - start < 1.5
