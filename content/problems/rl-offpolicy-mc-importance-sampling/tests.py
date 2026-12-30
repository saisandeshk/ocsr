import itertools
import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
weights, off_policy = mod.weights, mod.off_policy

BEHAVIOR = np.array([[0.5, 0.3, 0.2], [0.25, 0.25, 0.5]])
TARGET = np.array([[0.1, 0.9, 0.0], [0.5, 0.25, 0.25]])


def test_the_weight_is_the_product_of_all_steps():
    games = [
        [(0, 1, 5.0)],
        [(0, 0, 0.0), (1, 2, 1.0)],
        [(1, 0, 0.0), (1, 0, 0.0), (0, 1, 0.0)],
    ]
    np.testing.assert_allclose(
        weights(games, TARGET, BEHAVIOR), [3.0, 0.2 * 0.5, 2 * 2 * 3]
    )


def test_a_game_that_the_target_never_plays_has_no_weight():
    np.testing.assert_allclose(
        weights([[(0, 1, 1.0), (0, 2, 9.0)]], TARGET, BEHAVIOR), [0.0]
    )


def test_the_three_numbers_by_hand():
    # The weights are 3, 0.2 and 1, and the games won 4, 1 + 0.5 * 6 and 10.
    games = [[(0, 1, 4.0)], [(0, 0, 1.0), (1, 1, 6.0)], [(1, 1, 10.0)]]
    ordinary, weighted, effective = off_policy(games, TARGET, BEHAVIOR, 0.5)
    assert ordinary == pytest.approx((12 + 0.8 + 10) / 3)
    assert weighted == pytest.approx((12 + 0.8 + 10) / 4.2)
    assert effective == pytest.approx(4.2**2 / (9 + 0.04 + 1))


def test_a_game_without_weight_leaves_the_others_theirs():
    # The target never plays the second game: the weights are 3 and 0.
    games = [[(0, 1, 4.0)], [(0, 2, 7.0)]]
    assert off_policy(games, TARGET, BEHAVIOR, 1.0) == pytest.approx((6, 4, 1))


def test_the_same_player_gives_the_plain_mean():
    rng = np.random.default_rng(0)
    games = [
        [
            (int(rng.integers(2)), int(rng.integers(3)), float(rng.normal()))
            for _ in range(6)
        ]
        for _ in range(40)
    ]
    ordinary, weighted, effective = off_policy(games, BEHAVIOR, BEHAVIOR, 0.9)
    mean = np.mean([sum(0.9**t * r for t, (_, _, r) in enumerate(g)) for g in games])
    assert (
        ordinary == pytest.approx(mean)
        and weighted == pytest.approx(mean)
        and effective == pytest.approx(40)
    )


@pytest.mark.filterwarnings("error")
def test_logs_that_do_not_fit_say_nothing():
    ordinary, weighted, effective = off_policy(
        [[(0, 2, 7.0)], [(0, 2, 1.0)]], TARGET, BEHAVIOR, 1.0
    )
    assert ordinary == 0 and math.isnan(weighted) and effective == 0


def test_over_all_possible_games_the_ordinary_one_is_exact():
    # Each game of three steps in state 0 or 1 by turns,
    # as often as the behavior plays it.
    pay = np.array([[1.0, 2.0, 3.0], [0.0, 5.0, 1.0]])
    games, share, truth = [], [], 0.0
    for actions in itertools.product(range(3), repeat=3):
        game = [(t % 2, a, pay[t % 2, a]) for t, a in enumerate(actions)]
        games.append(game)
        share.append(np.prod([BEHAVIOR[s, a] for s, a, _ in game]))
        truth += np.prod([TARGET[s, a] for s, a, _ in game]) * sum(
            r for _, _, r in game
        )
    each = [off_policy([g], TARGET, BEHAVIOR, 1.0)[0] for g in games]
    assert np.dot(share, each) == pytest.approx(truth)


def test_a_single_game_counts_as_one_whatever_its_weight():
    ordinary, weighted, effective = off_policy(
        [[(0, 0, 2.0), (0, 0, 3.0)]], TARGET, BEHAVIOR, 1.0
    )
    assert (
        ordinary == pytest.approx(0.04 * 5)
        and weighted == pytest.approx(5)
        and effective == pytest.approx(1)
    )


def test_what_is_passed_in_stays_as_it_was():
    behavior, target = BEHAVIOR.copy(), TARGET.copy()
    games = [[(0, 1, 4.0), (1, 0, 2.0)]]
    got = off_policy(games, target, behavior, 0.9)
    assert [type(x) for x in got] == [float] * 3 and games == [
        [(0, 1, 4.0), (1, 0, 2.0)]
    ]
    np.testing.assert_array_equal(behavior, BEHAVIOR)
    np.testing.assert_array_equal(target, TARGET)
