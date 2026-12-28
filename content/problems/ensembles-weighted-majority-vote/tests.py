import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
vote_weights, weighted_vote, chance_right = (
    mod.vote_weights,
    mod.weighted_vote,
    mod.chance_right,
)


import numpy as np
import pytest


def test_the_weights_of_some_voters():
    got = vote_weights(np.array([0.5, 0.9, 0.1, 0.75]))
    assert np.allclose(got, [0, math.log(9), -math.log(9), math.log(3)])


def test_equal_weights_give_the_majority():
    answers = np.array([[0, 2, 1, 1], [0, 2, 2, 0], [1, 0, 2, 1]])
    assert weighted_vote(answers, np.ones(3)).tolist() == [0, 2, 2, 1]


def test_an_expert_outvotes_two_others():
    answers = np.array([[3, 0], [1, 1], [1, 1]])
    assert weighted_vote(answers, np.array([5.0, 2.0, 2.0])).tolist() == [3, 0]
    assert weighted_vote(answers, np.array([3.0, 2.0, 2.0])).tolist() == [1, 1]


def test_a_tie_goes_to_the_smallest_class():
    answers = np.array([[4, 1], [2, 2], [2, 0]])
    assert weighted_vote(answers, np.array([2.0, 1.0, 1.0])).tolist() == [2, 1]


def test_a_negative_weight_speaks_against_a_class():
    # The second voter is always wrong, and says 0.
    answers = np.array([[0], [0]])
    assert weighted_vote(
        np.vstack([answers, [[1]]]), np.array([0.5, -2.0, 0.1])
    ).tolist() == [1]


def test_three_voters_by_hand():
    # All three right, or two of them: 0.6 ** 3 + 3 * 0.6 ** 2 * 0.4.
    got = chance_right(np.full(3, 0.6), np.ones(3))
    assert got == pytest.approx(0.648) and type(got) is float


def test_a_draw_is_decided_by_a_coin():
    # 0.8 * 0.6 for sure, and half of the cases in which they differ.
    assert chance_right(np.array([0.8, 0.6]), np.ones(2)) == pytest.approx(
        0.48 + 0.5 * (0.32 + 0.12)
    )
    # 0.1 + 0.2 against 0.3 is a draw, although a computer finds a tiny difference.
    drawn = 0.9 * 0.2 * 0.4 + 0.1 * 0.8 * 0.6
    want = 0.9 * (1 - 0.2 * 0.4) + drawn / 2
    assert chance_right(
        np.array([0.8, 0.6, 0.9]), np.array([0.1, 0.2, 0.3])
    ) == pytest.approx(want)


def test_whoever_follows_one_voter_is_as_good_as_this_one():
    p = np.array([0.7, 0.85, 0.6])
    assert chance_right(p, np.array([0.0, 1.0, 0.0])) == pytest.approx(0.85)
    assert chance_right(p, np.array([0.0, -1.0, 0.0])) == pytest.approx(0.15)


def test_a_simulation_gives_the_same_chance():
    rng = np.random.default_rng(0)
    p = np.array([0.9, 0.55, 0.7, 0.3])
    w = vote_weights(p)
    truth = rng.integers(0, 2, size=100_000)
    answers = np.where(rng.random((4, 100_000)) < p[:, None], truth, 1 - truth)
    assert (weighted_vote(answers, w) == truth).mean() == pytest.approx(
        chance_right(p, w), abs=0.006
    )


def test_no_other_weights_are_better():
    rng = np.random.default_rng(1)
    for _ in range(4):
        p = rng.uniform(0.3, 0.95, size=5)
        best = chance_right(p, vote_weights(p))
        assert best >= p.max() - 1e-12
        assert all(
            chance_right(p, rng.normal(size=5)) <= best + 1e-12 for _ in range(15)
        )
