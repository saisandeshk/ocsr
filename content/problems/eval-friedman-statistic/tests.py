import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
mean_ranks, friedman, different_pairs = (
    mod.mean_ranks,
    mod.friedman,
    mod.different_pairs,
)


def test_the_ranks_of_one_row():
    assert mean_ranks(np.array([[0.9, 0.5, 0.7]])).tolist() == [1, 3, 2]


def test_equal_scores_share_their_places():
    scores = np.array(
        [[0.8, 0.8, 0.1, 0.3], [0.5, 0.5, 0.5, 0.9], [1.0, 1.0, 1.0, 1.0]]
    )
    want = np.array([[1.5, 1.5, 4, 3], [3, 3, 3, 1], [2.5, 2.5, 2.5, 2.5]])
    for row, ranks in zip(scores, want):
        assert mean_ranks(row[None]).tolist() == ranks.tolist()
    assert np.allclose(mean_ranks(scores), want.mean(axis=0))


def test_the_same_order_on_every_data_set():
    scores = np.tile([0.9, 0.8, 0.7], (4, 1)) + np.arange(4)[:, None]
    # 12 * 4 / 12 * (1 + 0 + 1).
    got = friedman(scores)
    assert got == pytest.approx(8) and type(got) is float


def test_no_difference_gives_zero():
    assert (
        friedman(np.ones((5, 4))) == 0
        and friedman(np.array([[1.0, 2.0], [2.0, 1.0]])) == 0
    )


def test_only_the_order_within_a_data_set_counts():
    rng = np.random.default_rng(0)
    scores = rng.normal(size=(9, 5))
    bent = np.exp(scores) * rng.uniform(1, 100, size=(9, 1))
    assert friedman(bent) == pytest.approx(friedman(scores)) and np.allclose(
        mean_ranks(bent), mean_ranks(scores)
    )


def test_the_critical_difference_decides_about_pairs():
    # Six data sets with the same order of three: CD = 2.343 * sqrt(12 / 36) = 1.35.
    # Only 1 and 3 are farther apart.
    scores = np.tile([0.3, 0.9, 0.6], (6, 1))
    got = different_pairs(scores)
    assert got == [(0, 1)] and all(type(v) is int for pair in got for v in pair)
    # With twenty it is 0.74, and all differ.
    assert different_pairs(np.tile([0.3, 0.9, 0.6], (20, 1))) == [
        (0, 1),
        (0, 2),
        (1, 2),
    ]


def test_without_a_difference_at_all_no_pair_is_named():
    # Two data sets: the statistic is 4, below the limit of 5.99.
    assert different_pairs(np.tile([0.3, 0.9, 0.6], (2, 1))) == []


def test_a_pair_that_is_far_apart_counts_only_if_the_statistic_does():
    # Mean ranks 1.75, 2.5, 2.5 and 3.25. CD = 2.569 * sqrt(20 / 60) = 1.483 is
    # reached, but the statistic is 12 * 10 / 20 * 1.125 = 6.75, and not above 7.81.
    scores = np.array([[4.0, 2, 2, 1]] * 5 + [[1.0, 1, 1, 1]] * 5)
    assert friedman(scores) == pytest.approx(6.75)
    assert different_pairs(scores) == []


def test_equal_methods_are_rarely_told_apart():
    rng = np.random.default_rng(1)
    hits = [bool(different_pairs(rng.normal(size=(15, 5)))) for _ in range(400)]
    assert np.mean(hits) < 0.08


def test_it_agrees_with_scipy():
    stats = pytest.importorskip("scipy.stats")
    scores = np.random.default_rng(2).normal(size=(12, 6))
    copy = scores.copy()
    assert friedman(scores) == pytest.approx(
        stats.friedmanchisquare(*scores.T).statistic
    )
    assert np.allclose(
        mean_ranks(scores), stats.rankdata(-scores, axis=1).mean(axis=0)
    ) and np.array_equal(scores, copy)
