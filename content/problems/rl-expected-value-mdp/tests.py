import warnings

import numpy as np
import pytest
from solution import error_of, exact_values, watched_values


def test_a_room_that_one_never_leaves():
    np.testing.assert_allclose(
        exact_values(np.array([[1.0]]), np.array([2.0]), 0.5), [4]
    )


def test_two_rooms_in_turn_by_hand():
    # V0 = 1 + V1 / 2 and V1 = V0 / 2
    np.testing.assert_allclose(
        exact_values(np.array([[0.0, 1.0], [1.0, 0.0]]), np.array([1.0, 0.0]), 0.5),
        [4 / 3, 2 / 3],
    )


def test_the_values_solve_their_equation():
    rng = np.random.default_rng(0)
    P, R = rng.dirichlet(np.ones(6), size=6), rng.normal(size=6)
    V = exact_values(P, R, 0.95)
    np.testing.assert_allclose(V, R + 0.95 * P @ V)


def test_without_looking_ahead_only_the_reward_counts():
    P, R = np.full((3, 3), 1 / 3), np.array([1.0, 2.0, 3.0])
    np.testing.assert_allclose(exact_values(P, R, 0.0), R)


def test_only_the_first_visit_of_a_walk_counts():
    R = np.array([1.0, 10.0])
    # From the first visit of room 0: 1 + 5 + 1 / 4. From that of room 1: 10 + 1 / 2.
    np.testing.assert_allclose(watched_values([[0, 1, 0]], R, 0.5), [6.25, 10.5])


def test_walks_are_averaged_for_each_room_by_itself():
    R = np.array([0.0, 4.0, 8.0])
    walks = [[0, 1], [0, 2], [2], [1]]
    np.testing.assert_allclose(watched_values(walks, R, 0.5), [(2 + 4) / 2, 4, 8])


def test_a_room_that_nobody_entered_is_unknown():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = watched_values([[0, 2]], np.array([1.0, 1.0, 1.0]), 0.5)
    assert np.isnan(got[1]) and not np.isnan(got[[0, 2]]).any()


def test_the_error_leaves_unknown_rooms_out():
    got = error_of(np.array([1.0, np.nan, 3.5]), np.array([1.2, 100.0, 3.0]))
    assert got == pytest.approx(0.5) and type(got) is float
    # An estimate that is too low is as wrong as one that is too high.
    low = error_of(np.array([1.0, 3.5]), np.array([3.0, 3.0]))
    assert low == pytest.approx(2)


def test_many_walks_come_close_to_the_exact_values():
    rng = np.random.default_rng(1)
    P, R = (
        np.array([[0.2, 0.8, 0.0], [0.0, 0.5, 0.5], [0.3, 0.0, 0.7]]),
        np.array([1.0, -2.0, 0.5]),
    )
    walks = []
    for _ in range(4000):
        walk = [int(rng.integers(3))]
        while len(walk) < 30:
            walk.append(int(rng.choice(3, p=P[walk[-1]])))
        walks.append(walk)
    assert error_of(watched_values(walks, R, 0.7), exact_values(P, R, 0.7)) < 0.08
