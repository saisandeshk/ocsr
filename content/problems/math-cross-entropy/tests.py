import math
import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
cross_entropy = _module.cross_entropy
mean_price = _module.mean_price


def test_a_small_case_by_hand():
    # Surprises of 1, 2 and 2 bits, for a half, a quarter and a quarter of the cases.
    got = cross_entropy(np.array([0.25, 0.25, 0.5]), np.array([0.5, 0.25, 0.25]))
    assert np.isclose(got, 0.25 * 1 + 0.25 * 2 + 0.5 * 2) and isinstance(got, float)


def test_the_two_arguments_are_not_the_same():
    p, q = np.array([0.9, 0.1]), np.array([0.5, 0.5])
    assert np.isclose(cross_entropy(p, q), 1)
    assert np.isclose(cross_entropy(q, p), -0.5 * math.log2(0.9) - 0.5 * math.log2(0.1))


def test_nobody_beats_the_truth():
    rng = np.random.default_rng(0)
    p = rng.dirichlet(np.ones(5))
    for q in rng.dirichlet(np.ones(5), size=50):
        assert cross_entropy(p, q) > cross_entropy(p, p)


def test_what_never_happens_costs_nothing():
    assert np.isclose(
        cross_entropy(np.array([0.0, 0.5, 0.5]), np.array([0.0, 0.5, 0.5])), 1
    )
    assert np.isclose(cross_entropy(np.array([0.0, 1.0]), np.array([0.75, 0.25])), 2)
    # Two bits for each of the two that happen, whatever was given to the first.
    p, q = np.array([0.0, 0.5, 0.5]), np.array([0.5, 0.25, 0.25])
    assert np.isclose(cross_entropy(p, q), 2)


def test_the_impossible_that_happens_is_infinite_without_a_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert cross_entropy(np.array([0.001, 0.999]), np.array([0.0, 1.0])) == math.inf
        assert cross_entropy(np.array([0.0, 1.0]), np.array([0.0, 1.0])) == 0


def test_another_base_is_another_unit():
    p, q = np.array([0.3, 0.7]), np.array([0.6, 0.4])
    want = -0.3 * math.log(0.6) - 0.7 * math.log(0.4)
    assert np.isclose(cross_entropy(p, q, base=np.e), want)


def test_the_price_of_four_days_by_hand():
    rain = np.array([True, False, False, True])
    forecast = np.array([0.5, 0.5, 0.75, 0.125])
    got = mean_price(rain, forecast)
    assert np.isclose(got, (1 + 1 + 2 + 3) / 4) and isinstance(got, float)


def test_sure_and_right_is_free_and_sure_and_wrong_is_infinite():
    rain = np.array([True, False])
    assert (
        mean_price(rain, np.array([1.0, 0.0])) == 0
        and mean_price(rain, np.array([1.0, 1.0])) == math.inf
    )


def test_many_days_come_close_to_the_formula():
    rain = np.random.default_rng(1).random(200_000) < 0.7
    want = cross_entropy(np.array([0.7, 0.3]), np.array([0.4, 0.6]))
    assert np.isclose(mean_price(rain, np.full(200_000, 0.4)), want, atol=0.01)


def test_nothing_is_changed():
    p, q = np.array([0.0, 1.0]), np.array([0.5, 0.5])
    cross_entropy(p, q)
    mean_price(np.array([True, False]), q)
    assert p.tolist() == [0, 1] and q.tolist() == [0.5, 0.5]
