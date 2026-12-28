import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
expect, maximize, em = mod.expect, mod.maximize, mod.em


import numpy as np
import pytest


def bag(seed, N=400, shares=(0.3, 0.7), p=(0.2, 0.7)):
    rng = np.random.default_rng(seed)
    coin = rng.choice(len(p), size=N, p=shares)
    tosses = rng.integers(8, 20, size=N)
    return rng.binomial(tosses, np.array(p)[coin]), tosses


def test_one_row_by_hand():
    # Two heads in three tosses: 0.5 * 0.4 ** 2 * 0.6 against 0.5 * 0.8 ** 2 * 0.2.
    r, total = expect(
        np.array([2]), np.array([3]), np.array([0.5, 0.5]), np.array([0.4, 0.8])
    )
    a, b = 0.5 * 0.096, 0.5 * 0.128
    assert np.allclose(r, [[a / (a + b), b / (a + b)]]) and total == pytest.approx(
        math.log(a + b)
    )
    assert type(total) is float


def test_shares_and_rows_agree_with_loops():
    heads, tosses = bag(0, N=12)
    shares, p = np.array([0.2, 0.5, 0.3]), np.array([0.1, 0.5, 0.8])
    r, total = expect(heads, tosses, shares, p)
    parts = [
        [s * q**h * (1 - q) ** (m - h) for s, q in zip(shares, p)]
        for h, m in zip(heads.tolist(), tosses.tolist())
    ]
    assert r.shape == (12, 3) and np.allclose(
        r, [[x / sum(row) for x in row] for row in parts]
    )
    assert total == pytest.approx(sum(math.log(sum(row)) for row in parts))


def test_a_million_tosses_do_not_end_in_nan():
    heads, tosses = np.array([500_100, 0]), np.array([1_000_000, 3])
    r, total = expect(heads, tosses, np.array([0.5, 0.5]), np.array([0.5, 0.5002]))
    gap = 500_100 * math.log(0.5002 / 0.5) + 499_900 * math.log(0.4998 / 0.5)
    assert r[0, 1] == pytest.approx(1 / (1 + math.exp(-gap))) and math.isfinite(total)


def test_sure_rows_are_counted_for_their_coin():
    heads, tosses = np.array([1, 3, 8]), np.array([10, 10, 10])
    shares, p = maximize(heads, tosses, np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]))
    assert np.allclose(shares, [2 / 3, 1 / 3]) and np.allclose(p, [0.2, 0.8])


def test_tosses_count_and_not_rows():
    # A row with 90 tosses says nine times as much as one with 10.
    shares, p = maximize(
        np.array([90, 0]), np.array([90, 10]), np.array([[0.5, 0.5], [0.5, 0.5]])
    )
    assert np.allclose(p, [0.9, 0.9]) and np.allclose(shares, [0.5, 0.5])


def test_the_coins_are_found():
    heads, tosses = bag(1, N=3000)
    shares, p, _ = em(heads, tosses, np.array([0.5, 0.5]), np.array([0.4, 0.5]), 200)
    assert np.allclose(p, [0.2, 0.7], atol=0.02) and np.allclose(
        shares, [0.3, 0.7], atol=0.03
    )


def test_the_total_never_falls():
    heads, tosses = bag(2)
    _, _, totals = em(heads, tosses, np.full(3, 1 / 3), np.array([0.3, 0.5, 0.6]), 60)
    assert (
        len(totals) == 60
        and all(b >= a - 1e-9 for a, b in zip(totals, totals[1:]))
        and totals[-1] > totals[0] + 1
    )


def test_two_equal_coins_stay_equal():
    heads, tosses = bag(3)
    _, p, totals = em(heads, tosses, np.array([0.5, 0.5]), np.array([0.6, 0.6]), 50)
    mean = heads.sum() / tosses.sum()
    assert (
        np.allclose(p, [mean, mean])
        and totals[-1]
        < em(heads, tosses, np.full(2, 0.5), np.array([0.4, 0.6]), 50)[2][-1]
    )


def test_no_rounds_leave_the_guess():
    heads, tosses = bag(4)
    guess = np.array([0.4, 0.6]), np.array([0.3, 0.9])
    shares, p, totals = em(heads, tosses, *guess, 0)
    assert shares.tolist() == [0.4, 0.6] and p.tolist() == [0.3, 0.9] and totals == []
    em(heads, tosses, *guess, 3)
    assert guess[0].tolist() == [0.4, 0.6] and guess[1].tolist() == [0.3, 0.9]
