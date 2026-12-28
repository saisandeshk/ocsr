import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
softmax = _module.softmax
temperature_for = _module.temperature_for


def worth(p):
    p = p[p > 0]
    return np.exp(-np.sum(p * np.log(p)))


def test_two_scores_by_hand():
    # exp(ln 3) : exp(0) is 3 : 1, and at half the temperature 9 : 1.
    z = np.array([np.log(3), 0.0])
    assert np.allclose(softmax(z, 1), [0.75, 0.25]) and np.allclose(
        softmax(z, 0.5), [0.9, 0.1]
    )


def test_adding_a_number_to_all_scores_changes_nothing():
    z = np.array([1.0, -2.0, 0.5])
    assert np.allclose(softmax(z, 0.8), softmax(z + 5, 0.8)) and np.allclose(
        softmax(z, 0.8), softmax(z - 1e4, 0.8)
    )


def test_large_scores_and_extreme_temperatures():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert np.allclose(
            softmax(np.array([1000.0, 1001.0]), 1), [1 / (1 + np.e), np.e / (1 + np.e)]
        )
        assert np.allclose(softmax(np.array([-1000.0, 1000.0, 999.0]), 1e-6), [0, 1, 0])
        assert np.allclose(softmax(np.array([-3.0, 1.0, 9.0]), 1e6), 1 / 3, atol=1e-5)


def test_two_scores_where_the_answer_is_known():
    # At T = 1, the weights are 3 : 1.
    z = np.array([np.log(3), 0.0])
    got = temperature_for(z, worth(np.array([0.75, 0.25])))
    assert np.isclose(got, 1, rtol=1e-5) and isinstance(got, float)


def test_the_number_of_choices_is_met():
    rng = np.random.default_rng(0)
    for V in (3, 50, 2000):
        z = 5 * rng.normal(size=V)
        for choices in (1.05, V / 3 + 0.5, V - 0.5):
            got = temperature_for(z, choices)
            assert np.isclose(worth(softmax(z, got)), choices, rtol=1e-6), (V, choices)


def test_more_choices_need_more_heat():
    z = np.random.default_rng(1).normal(size=30)
    T = [temperature_for(z, c) for c in (1.5, 5, 15, 29)]
    assert T == sorted(T) and T[0] < T[-1]


def test_scores_twice_as_far_apart_need_twice_the_heat():
    z = np.array([4.0, 2.0, 1.0, 0.0])
    assert np.isclose(
        temperature_for(2 * z, 2.5), 2 * temperature_for(z, 2.5), rtol=1e-5
    )


def test_whole_numbers_and_unchanged_scores():
    z = np.array([3, 1, 2])
    softmax(z, 0.5)
    assert np.isclose(worth(softmax(z, temperature_for(z, 2))), 2) and z.tolist() == [
        3,
        1,
        2,
    ]
