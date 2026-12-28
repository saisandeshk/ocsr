import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mdn_loss, mixture_mean = _module.mdn_loss, _module.mixture_mean

HALF = 0.5 * math.log(2 * math.pi)


def test_one_bell_at_its_center():
    assert np.isclose(
        mdn_loss(np.array([[7.0, 1.5, math.log(2.0)]]), np.array([1.5])),
        HALF + math.log(2),
    )


def test_one_bell_is_the_squared_error_and_a_constant():
    y = np.array([1.0, 2.0, 6.0])
    raw = np.repeat([[0.0, 2.0, 0.0]], 3, axis=0)
    got = mdn_loss(raw, y)
    assert np.isclose(got, HALF + (1 + 0 + 16) / 6) and type(got) is float


def test_two_bells_agree_with_the_sum_written_out():
    rng = np.random.default_rng(0)
    raw, y = rng.normal(size=(5, 9)), rng.normal(size=5)
    want = 0.0
    for row, value in zip(raw, y):
        shares = [math.exp(s) for s in row[:3]]
        density = 0.0
        for k in range(3):
            sigma = math.exp(row[6 + k])
            bell = math.exp(-((value - row[3 + k]) ** 2) / (2 * sigma**2)) / (
                sigma * math.sqrt(2 * math.pi)
            )
            density += shares[k] / sum(shares) * bell
        want -= math.log(density) / 5
    assert np.isclose(mdn_loss(raw, y), want)


def test_a_far_value_has_an_exact_loss():
    # Two equal bells of width 0.1 at 0 and at 1, and the value 1001:
    # only the nearer one counts.
    raw = np.array([[3.0, 3.0, 0.0, 1.0, math.log(0.1), math.log(0.1)]])
    want = 0.5 * (1000 / 0.1) ** 2 + math.log(0.1) + HALF + math.log(2)
    assert np.isclose(mdn_loss(raw, np.array([1001.0])), want, rtol=1e-12)


def test_large_scores_do_not_overflow():
    raw = np.array([[1000.0, 998.0, 5.0, -5.0, 0.0, 0.0]])
    share = 1 / (1 + math.exp(-2))
    with np.errstate(all="raise", under="ignore"):
        assert np.isclose(mdn_loss(raw, np.array([5.0])), HALF - math.log(share))
        assert np.isclose(mixture_mean(raw)[0], 5 * share - 5 * (1 - share))


def test_the_mean_of_each_mixture():
    raw = np.array(
        [[math.log(3), 0.0, 4.0, 8.0, 1.0, -9.0], [0.0, 0.0, -2.0, 2.0, 0.0, 0.0]]
    )
    assert np.allclose(mixture_mean(raw), [5, 0])


def test_two_bells_describe_two_answers_better_than_one():
    y = np.array([-2.0, -2.1, 2.1, 2.0])
    one = np.repeat([[0.0, 0.0, math.log(2.0)]], 4, axis=0)
    two = np.repeat([[0.0, 0.0, -2.0, 2.0, math.log(0.1), math.log(0.1)]], 4, axis=0)
    assert mdn_loss(two, y) < 0 < 2 < mdn_loss(one, y)


def test_what_is_passed_in_stays():
    raw, y = np.ones((2, 6)), np.zeros(2)
    mdn_loss(raw, y)
    mixture_mean(raw)
    assert (raw == 1).all() and (y == 0).all()
