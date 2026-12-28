import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
win_rate, at_equal_length = mod.win_rate, mod.at_equal_length


def sigma(z):
    return 1 / (1 + np.exp(-z))


def made(n, a, b, seed):
    rng = np.random.default_rng(seed)
    old = rng.uniform(20, 400, n)
    new = old * np.exp(rng.normal(0.2, 0.6, n))
    return (rng.random(n) < sigma(a + b * np.log(new / old))).astype(float), new, old


def test_a_tie_is_half_a_win():
    assert (
        win_rate(np.array([1, 0, 0.5, 1])) == 0.625
        and win_rate(np.array([0.5, 0.5])) == 0.5
    )


def test_equal_groups_give_exact_numbers():
    # Of the pairs that are twice as long, 3 of 4 are won.
    # Of those that are half as long, 1 of 4.
    wins = np.array([1, 1, 1, 0, 1, 0, 0, 0.0])
    new, old = np.array([2.0] * 4 + [1.0] * 4), np.array([1.0] * 4 + [2.0] * 4)
    rate, b = at_equal_length(wins, new, old)
    assert rate == pytest.approx(0.5, abs=1e-6) and b == pytest.approx(
        np.log(3) / np.log(2), abs=1e-6
    )


def test_the_slope_of_the_loss_is_zero_there():
    wins, new, old = made(500, 0.3, 0.8, 1)
    rate, b = at_equal_length(wins, new, old)
    x = np.log(new / old)
    p = sigma(np.log(rate / (1 - rate)) + b * x)
    assert np.mean(p - wins) == pytest.approx(0, abs=1e-6) and np.mean(
        (p - wins) * x
    ) == pytest.approx(0, abs=1e-6)


def test_a_model_that_is_only_longer_is_no_better():
    wins, new, old = made(40_000, 0.0, 1.5, 2)
    assert win_rate(wins) > 0.55 and at_equal_length(wins, new, old) == pytest.approx(
        (0.5, 1.5), abs=0.03
    )


def test_a_model_that_is_really_better_stays_better():
    wins, new, old = made(40_000, 0.5, 0.0, 3)
    rate, b = at_equal_length(wins, new, old)
    assert (
        rate == pytest.approx(sigma(0.5), abs=0.01)
        and rate == pytest.approx(win_rate(wins), abs=0.01)
        and abs(b) < 0.05
    )


def test_ties_are_used_as_well():
    wins, new, old = made(300, 0.2, 1.0, 4)
    wins[::3] = 0.5
    rate, b = at_equal_length(wins, new, old)
    x = np.log(new / old)
    assert np.mean(sigma(np.log(rate / (1 - rate)) + b * x) - wins) == pytest.approx(
        0, abs=1e-6
    )


def test_the_unit_of_the_length_does_not_matter():
    wins, new, old = made(400, 0.1, 0.7, 5)
    assert at_equal_length(wins, 6 * new, 6 * old) == pytest.approx(
        at_equal_length(wins, new, old)
    )


def test_swapping_the_models_turns_it_around():
    wins, new, old = made(400, 0.4, 0.7, 6)
    rate, b = at_equal_length(wins, new, old)
    assert at_equal_length(1 - wins, old, new) == pytest.approx((1 - rate, b))
