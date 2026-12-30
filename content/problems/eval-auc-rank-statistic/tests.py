import time

import numpy as np
import pytest
from _load import load_solution

auc_rank = load_solution(__file__).auc_rank


def pairs(scores, labels):
    """All pairs, one by one."""
    a, b = scores[labels == 1][:, None], scores[labels == 0]
    return np.mean((a > b) + 0.5 * (a == b))


def test_three_of_four_pairs():
    assert auc_rank(np.array([0.1, 0.4, 0.35, 0.8]), np.array([0, 0, 1, 1])) == 0.75


def test_a_perfect_order_and_the_opposite():
    y = np.array([0, 1, 1, 0, 1])
    assert auc_rank(np.array([1.0, 5.0, 4.0, 2.0, 3.0]), y) == 1.0
    assert auc_rank(np.array([9.0, 5.0, 4.0, 8.0, 3.0]), y) == 0.0


def test_an_equal_pair_counts_one_half():
    assert auc_rank(np.array([0.3, 0.3]), np.array([1, 0])) == 0.5
    assert auc_rank(np.array([0.1, 0.35, 0.35, 0.8]), np.array([0, 0, 1, 1])) == 0.875


def test_the_order_of_equal_scores_does_not_matter():
    s = np.array([0.5, 0.5, 0.5, 0.5, 0.9])
    assert auc_rank(s, np.array([1, 1, 0, 0, 0])) == auc_rank(
        s, np.array([0, 0, 1, 1, 0])
    )


def test_it_agrees_with_counting_all_pairs():
    rng = np.random.default_rng(0)
    for n in (5, 20, 80):
        for scores in (rng.normal(size=n), rng.integers(0, 6, size=n) / 5):
            labels = np.append(rng.integers(0, 2, size=n - 2), [0, 1])
            assert np.isclose(auc_rank(scores, labels), pairs(scores, labels))


def test_only_the_order_of_the_scores_counts():
    rng = np.random.default_rng(1)
    s, y = rng.normal(size=40), np.arange(40) % 2
    assert np.isclose(auc_rank(s, y), auc_rank(np.exp(3 * s), y))
    assert np.isclose(auc_rank(s, y), 1 - auc_rank(-s, y))


def test_one_positive_among_many():
    assert np.isclose(auc_rank(np.arange(10.0), np.arange(10) == 7), 7 / 9)


def test_many_examples_take_one_sorting():
    rng = np.random.default_rng(2)
    s, y = rng.normal(size=100_000), rng.integers(0, 2, size=100_000)
    start = time.thread_time()
    got = auc_rank(s, y)
    took = time.thread_time() - start
    assert abs(got - 0.5) < 0.01 and took < 1, f"{took:.1f} seconds"


def test_what_cannot_be_answered_is_an_error():
    for scores, labels in (
        ([1, 2], [1, 1]),
        ([1, 2], [0, 0]),
        ([1, 2], [0, 2]),
        ([1, 2, 3, 4], [0, 0, 1, 2]),
        ([1, 2, 3], [0, 1]),
    ):
        with pytest.raises(ValueError):
            auc_rank(np.array(scores), np.array(labels))


def test_the_arrays_are_left_as_they_were():
    s, y = np.array([3.0, 1.0, 2.0]), np.array([1, 0, 1])
    auc_rank(s, y)
    assert np.array_equal(s, [3.0, 1.0, 2.0]) and np.array_equal(y, [1, 0, 1])
