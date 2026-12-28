import numpy as np
import pytest
from solution import chance, ratings, strengths


def test_two_players_by_their_duels():
    p = strengths(np.array([[0, 30], [10, 0]]))
    assert p[0] / p[1] == pytest.approx(3.0)
    assert p[0] * p[1] == pytest.approx(1.0)


def test_equal_players_have_equal_strengths():
    np.testing.assert_allclose(
        strengths(np.array([[0, 5, 5], [5, 0, 5], [5, 5, 0]])), 1.0
    )


def test_one_step_by_hand():
    # Won 3, 1 and 2. With strengths of 1, four duels each are divided by 2.
    p = strengths(np.array([[0, 1, 2], [1, 0, 0], [0, 2, 0]]), steps=1)
    raw = np.array([3 / 2, 1 / 2, 2 / 2])
    np.testing.assert_allclose(p, raw / np.prod(raw) ** (1 / 3))


def test_everybody_has_won_as_often_as_expected():
    rng = np.random.default_rng(0)
    wins = rng.integers(1, 20, size=(6, 6)) * (1 - np.eye(6, dtype=int))
    p = strengths(wins)
    expected = ((wins + wins.T) * p[:, None] / (p[:, None] + p)).sum(axis=1)
    np.testing.assert_allclose(expected, wins.sum(axis=1), rtol=1e-6)


def test_weak_opponents_count_for_less():
    # 0 beats the weak 3 again and again. 1 beats the strong 2.
    wins = np.array([[0, 0, 1, 40], [0, 0, 6, 0], [6, 4, 0, 5], [4, 0, 1, 0]])
    p = strengths(wins)
    assert p[1] > p[0]
    assert wins[0].sum() > wins[1].sum()


def test_ten_times_as_strong_is_four_hundred_points():
    np.testing.assert_allclose(ratings(np.array([1.0, 10.0, 0.1])), [1000, 1400, 600])


def test_the_chance_from_ratings_is_that_of_the_strengths():
    p = np.array([0.5, 2.0, 4.0])
    for i, j in ((0, 1), (2, 0), (1, 1)):
        assert chance(ratings(p), i, j) == pytest.approx(p[i] / (p[i] + p[j]))
    assert type(chance(ratings(p), 0, 1)) is float


def test_strengths_are_found_again_from_many_duels():
    truth, rng = np.array([0.4, 0.8, 1.0, 3.125]), np.random.default_rng(1)
    wins = np.zeros((4, 4), dtype=int)
    for i in range(4):
        for j in range(i):
            wins[i, j] = rng.binomial(20_000, truth[i] / (truth[i] + truth[j]))
            wins[j, i] = 20_000 - wins[i, j]
    np.testing.assert_allclose(strengths(wins), truth, rtol=0.03)


def test_the_table_is_not_changed():
    wins = np.array([[0, 3], [2, 0]])
    strengths(wins)
    assert wins.tolist() == [[0, 3], [2, 0]]
