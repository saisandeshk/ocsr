import numpy as np
import pytest
from solution import learn_by_ends, learn_by_steps, surprises


def test_the_surprise_of_each_step_by_hand():
    V = np.array([1.0, 4.0])
    # 2 + 0.5 * 4 - 1, then 3 + 0 - 4
    np.testing.assert_allclose(surprises([(0, 2.0), (1, 3.0)], V, 0.5), [3, -1])


def test_nothing_comes_after_the_last_step():
    np.testing.assert_allclose(surprises([(0, 0.0)], np.array([7.0]), 1.0), [-7])


def test_all_surprises_together_are_the_return_minus_the_first_guess():
    rng = np.random.default_rng(0)
    game, V, gamma = (
        [(int(rng.integers(4)), rng.normal()) for _ in range(8)],
        rng.normal(size=4),
        0.9,
    )
    d = gamma ** np.arange(8)
    assert d @ surprises(game, V, gamma) == pytest.approx(
        d @ [r for _, r in game] - V[game[0][0]]
    )


def test_each_step_sees_what_the_last_one_changed():
    # State 0 goes from 0 to 1. Then state 1 from 0 to 1.5.
    # The second visit of 0 sees 1.
    game = [(0, 2.0), (1, 2.0), (0, 0.0)]
    # Second step: 2 + 1 - 0 = 3, times a half. Third: 0 - 1, times a half.
    np.testing.assert_allclose(
        learn_by_steps([game], np.zeros(2), 0.5, 1.0), [0.5, 1.5]
    )


def test_learning_by_ends_uses_what_really_came():
    game = [(0, 1.0), (1, 4.0)]
    # Returns 1 + 0.5 * 4 = 3 and 4
    np.testing.assert_allclose(
        learn_by_ends([game], np.array([1.0, 0.0]), 0.5, 0.5), [2, 2]
    )


def test_a_state_that_comes_twice_moves_twice():
    game = [(0, 0.0), (0, 8.0)]
    # Returns 8 and 8: from 0 to 4, and from 4 to 6
    np.testing.assert_allclose(learn_by_ends([game], np.zeros(1), 0.5, 1.0), [6])


def test_games_follow_each_other_with_the_same_table():
    game = [(0, 4.0)]
    for learn in (learn_by_steps, learn_by_ends):
        np.testing.assert_allclose(learn([game, game], np.zeros(1), 0.5, 1.0), [3])


def test_true_values_leave_nothing_to_learn():
    # A world without chance: 0, then 1, then the end, with the rewards 1 and 2
    V = np.array([1 + 0.5 * 2, 2.0])
    np.testing.assert_allclose(
        learn_by_steps([[(0, 1.0), (1, 2.0)]] * 5, V, 0.3, 0.5), V
    )


def test_both_ways_find_the_values_of_a_random_walk():
    rng = np.random.default_rng(1)

    def game():
        s, steps = 1, []
        while 0 <= s <= 2:
            t = s + rng.choice([-1, 1])
            steps.append((s, float(t == 3)))
            s = t
        return steps

    games = [game() for _ in range(12_000)]
    for learn in (learn_by_steps, learn_by_ends):
        np.testing.assert_allclose(
            learn(games, np.zeros(3), 0.002, 1.0), [0.25, 0.5, 0.75], atol=0.06
        )


def test_the_table_at_the_start_is_not_changed():
    start = np.zeros(2)
    learn_by_steps([[(0, 1.0)]], start, 0.5, 1.0)
    learn_by_ends([[(1, 1.0)]], start, 0.5, 1.0)
    np.testing.assert_array_equal(start, 0)
