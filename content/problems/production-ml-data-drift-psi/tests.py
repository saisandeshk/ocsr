import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
psi, chance_limit = mod.psi, mod.chance_limit


def test_the_same_values_have_not_moved():
    x = np.random.default_rng(0).normal(size=1000)
    assert math.isclose(psi(x, x), 0, abs_tol=1e-12)


def test_two_bins_by_hand():
    # The edge is 2.5. Two and two values on one side; three and one on the other,
    # each with half a row more.
    got = psi(np.array([1.0, 2.0, 3.0, 4.0]), np.array([0.0, -5.0, 1.0, 99.0]), bins=2)
    q = np.array([3.5, 1.5]) / 5
    assert math.isclose(got, float(np.sum((q - 0.5) * np.log(q / 0.5))))


def test_a_value_on_an_edge_belongs_above_it():
    # The edge is 2. Of the reference, 1 value lies below it and 2 above or on it.
    got = psi(np.array([1.0, 2.0, 3.0]), np.array([2.0, 2.0, 2.0]), bins=2)
    p, q = np.array([1.5, 2.5]) / 4, np.array([0.5, 3.5]) / 4
    assert math.isclose(got, float(np.sum((q - p) * np.log(q / p))))
    # The edge is 1. The shares are 3/8 and 5/8, and then 1/6 and 5/6.
    got = psi(np.array([0.0, 1.0, 2.0]), np.array([1.0, 2.0]), bins=2)
    assert math.isclose(got, 5 / 24 * math.log(3))


def test_values_far_outside_stay_finite():
    x = np.random.default_rng(0).normal(size=500)
    assert 1 < psi(x, np.full(300, 1e9)) < 20


def test_a_larger_shift_gives_a_larger_number():
    rng = np.random.default_rng(1)
    x = rng.normal(size=5000)
    got = [psi(x, rng.normal(s, 1, 5000)) for s in (0, 0.2, 0.5, 1, 2)]
    assert got == sorted(got) and got[0] < 0.02 and got[-1] > 1


def test_the_number_of_bins_can_be_chosen():
    x, y = np.random.default_rng(2).normal(size=(2, 400))
    assert len({round(psi(x, y, bins=b), 9) for b in (2, 5, 10, 20)}) == 4


def test_the_limit_shrinks_with_the_size_of_the_window():
    x = np.random.default_rng(3).normal(size=4000)
    small, large = (
        chance_limit(x, rows, np.random.default_rng(0)) for rows in (40, 2000)
    )
    assert small > 10 * large and 0.2 < small < 1


def test_quiet_windows_rarely_cross_the_limit():
    rng = np.random.default_rng(4)
    x = rng.gamma(2, 1, 5000)
    limit = chance_limit(x, 100, rng, runs=400)
    share = np.mean([psi(x, rng.gamma(2, 1, 100)) > limit for _ in range(600)])
    assert 0.02 < share < 0.09


def test_the_limit_is_the_95_percent_quantile_of_the_draws():
    x = np.random.default_rng(5).normal(size=300)
    rng = np.random.default_rng(6)
    want = np.quantile([psi(x, rng.choice(x, 30), 4) for _ in range(50)], 0.95)
    assert math.isclose(
        chance_limit(x, 30, np.random.default_rng(6), runs=50, bins=4), want
    )
