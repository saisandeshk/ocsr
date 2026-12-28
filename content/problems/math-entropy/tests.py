import math
import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
entropy = _module.entropy
choices = _module.choices


def test_a_fair_coin_has_one_bit():
    got = entropy(np.array([0.5, 0.5]))
    assert (
        np.isclose(got, 1)
        and isinstance(got, float)
        and np.isclose(choices(np.array([0.5, 0.5])), 2)
    )


def test_equal_cases_count_as_what_they_are():
    for K in (1, 3, 10, 50_000):
        p = np.full(K, 1 / K)
        assert np.isclose(entropy(p), np.log2(K)) and np.isclose(choices(p), K), K


def test_unequal_cases_by_hand():
    # Surprises of 1, 2, 3 and 3 bits.
    assert np.isclose(
        entropy(np.array([0.5, 0.25, 0.125, 0.125])), 0.5 + 0.5 + 0.375 + 0.375
    )


def test_cases_that_never_happen_change_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = entropy(np.array([0.0, 0.3, 0.0, 0.7]))
    assert np.isclose(got, entropy(np.array([0.3, 0.7])), rtol=1e-14)


def test_a_certain_case_has_no_surprise():
    for p in ([1.0], [0.0, 1.0, 0.0]):
        got = entropy(np.array(p))
        assert got == 0 and math.copysign(1, got) == 1 and choices(np.array(p)) == 1


def test_another_base_is_another_unit():
    p = np.array([0.2, 0.5, 0.3])
    want = -(0.2 * math.log(0.2) + 0.5 * math.log(0.5) + 0.3 * math.log(0.3))
    assert np.isclose(entropy(p, base=np.e), want)
    assert np.isclose(entropy(p, base=10), want / math.log(10)) and np.isclose(
        entropy(p), want / math.log(2)
    )


def test_independent_draws_add_up():
    p, q = np.array([0.1, 0.9]), np.array([0.2, 0.3, 0.5])
    both = np.outer(p, q).ravel()
    assert np.isclose(entropy(both), entropy(p) + entropy(q))
    assert np.isclose(choices(both), choices(p) * choices(q))


def test_nothing_is_more_uncertain_than_equal_cases():
    for p in np.random.default_rng(0).dirichlet(np.ones(6), size=50):
        assert 1 <= choices(p) < 6


def test_the_distribution_stays_as_it_was():
    p = np.array([0.0, 0.4, 0.6])
    entropy(p)
    choices(p)
    assert p.tolist() == [0.0, 0.4, 0.6]
