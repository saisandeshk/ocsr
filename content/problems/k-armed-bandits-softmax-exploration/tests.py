import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
softmax_probabilities, temperature_for = mod.softmax_probabilities, mod.temperature_for


def test_two_arms_by_hand():
    # The difference is T * ln 3, so the better one is taken three times as often.
    p = softmax_probabilities(np.array([2.0, 2.0 + 0.5 * math.log(3)]), 0.5)
    np.testing.assert_allclose(p, [0.25, 0.75])


def test_it_agrees_with_the_formula_for_five_arms():
    q = np.array([0.3, -1.2, 0.8, 0.8, 0.0])
    want = [math.exp(x / 0.7) for x in q]
    np.testing.assert_allclose(
        softmax_probabilities(q, 0.7), np.array(want) / sum(want)
    )


def test_equal_arms_are_equally_probable():
    np.testing.assert_allclose(softmax_probabilities(np.full(4, 3.0), 0.01), 0.25)


def test_a_high_temperature_forgets_the_differences():
    np.testing.assert_allclose(
        softmax_probabilities(np.array([1.0, 5.0, 9.0]), 1e7), 1 / 3, atol=1e-6
    )


@pytest.mark.filterwarnings("error::RuntimeWarning")
def test_large_values_at_a_low_temperature_do_not_overflow():
    p = softmax_probabilities(np.array([1000.0, 999.0, -1000.0]), 0.001)
    np.testing.assert_allclose(p, [1, 0, 0], atol=1e-12)
    np.testing.assert_allclose(softmax_probabilities(np.array([-1e6, -1e6]), 0.5), 0.5)


def test_the_temperature_for_two_arms_has_a_formula():
    # share / (1 - share) = exp(difference / T)
    for share in (0.55, 0.9, 0.999):
        want = 0.3 / math.log(share / (1 - share))
        assert temperature_for(np.array([0.2, 0.5]), share) == pytest.approx(
            want, rel=1e-4
        )


def test_the_best_arm_gets_its_share():
    q = np.array([0.1, 0.4, 0.35, -2.0, 0.0])
    for share in (0.21, 0.3, 0.6, 0.95):
        t = temperature_for(q, share)
        assert isinstance(t, float) and t > 0
        assert softmax_probabilities(q, t)[1] == pytest.approx(share, abs=1e-6)


def test_the_temperature_grows_with_the_unit_of_the_reward():
    q = np.array([0.02, 0.05, 0.01])
    small = temperature_for(q, 0.8)
    for factor in (0.001, 10.0, 1e5):
        assert temperature_for(factor * q, 0.8) == pytest.approx(
            factor * small, rel=1e-4
        )


def test_the_values_stay_as_they_were():
    q = np.array([3.0, 1.0, 2.0])
    softmax_probabilities(q, 0.5)
    temperature_for(q, 0.5)
    np.testing.assert_array_equal(q, [3, 1, 2])
