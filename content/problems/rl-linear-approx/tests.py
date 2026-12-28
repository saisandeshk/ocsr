import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
linear_td_update, learn_weights = mod.linear_td_update, mod.learn_weights


def test_one_step_by_hand():
    # The guess here is 1 * 2 + 3 * 1 = 5, the one there 4.
    # The surprise is 2 + 0.5 * 4 - 5 = -1.
    w = linear_td_update(
        np.array([1.0, 3.0, 9.0]),
        np.array([2.0, 1.0, 0.0]),
        2.0,
        np.array([4.0, 0.0, 0.0]),
        0.5,
        0.1,
    )
    np.testing.assert_allclose(w, [0.8, 2.9, 9.0])


def test_the_end_of_a_game_has_zeros_as_features():
    w = linear_td_update(
        np.array([2.0, -1.0]), np.array([1.0, 1.0]), 5.0, np.zeros(2), 0.9, 0.5
    )
    np.testing.assert_allclose(w, [4.0, 1.0])


def test_a_feature_that_is_zero_is_not_blamed():
    w = linear_td_update(
        np.array([1.0, 1.0, 1.0]),
        np.array([0.0, 3.0, 0.0]),
        1.0,
        np.array([5.0, 0.0, 5.0]),
        1.0,
        0.1,
    )
    assert w[0] == 1 and w[2] == 1 and w[1] == pytest.approx(1 + 0.1 * 8 * 3)


def test_the_steps_build_on_each_other():
    features = np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 2.0]])
    w = learn_weights([(0, 1.0, 1), (1, 0.0, 2), (2, 2.0, None)], features, 0.5, 0.5)
    want = np.zeros(2)
    for x, r, y in (([1, 0], 1, [1, 1]), ([1, 1], 0, [1, 2]), ([1, 2], 2, [0, 0])):
        want = want + 0.5 * (r + 0.5 * np.dot(want, y) - np.dot(want, x)) * np.array(x)
    np.testing.assert_allclose(w, want)


def test_with_one_feature_for_each_place_it_is_a_table():
    rng = np.random.default_rng(0)
    steps = [
        (
            int(rng.integers(5)),
            float(rng.normal()),
            None if rng.random() < 0.2 else int(rng.integers(5)),
        )
        for _ in range(200)
    ]
    V = np.zeros(5)
    for s, r, t in steps:
        V[s] += 0.3 * (r + (0 if t is None else 0.8 * V[t]) - V[s])
    np.testing.assert_allclose(learn_weights(steps, np.eye(5), 0.8, 0.3), V)


def test_it_finds_values_that_lie_on_a_line():
    # Nine places, always one to the right, and 0.1 for each step:
    # place s is worth 0.1 * (9 - s).
    steps = [(s, 0.1, s + 1 if s < 8 else None) for s in range(9)] * 500
    features = np.stack([np.ones(9), np.arange(9) / 9], axis=1)
    w = learn_weights(steps, features, 1.0, 0.1)
    np.testing.assert_allclose(features @ w, 0.1 * (9 - np.arange(9)), atol=1e-6)


def test_no_steps_leave_the_weights_at_zero():
    np.testing.assert_array_equal(
        learn_weights([], np.ones((4, 3)), 0.9, 0.1), np.zeros(3)
    )


def test_what_is_passed_in_stays_as_it_was():
    w, x, y = np.ones(2), np.array([1.0, 2.0]), np.array([0.0, 1.0])
    linear_td_update(w, x, 1.0, y, 0.9, 0.1)
    features = np.array([[1.0, 2.0], [3.0, 4.0]])
    learn_weights([(0, 1.0, 1), (1, 1.0, None)], features, 0.9, 0.1)
    np.testing.assert_array_equal(w, [1, 1])
    np.testing.assert_array_equal(x, [1, 2])
    np.testing.assert_array_equal(features, [[1, 2], [3, 4]])
