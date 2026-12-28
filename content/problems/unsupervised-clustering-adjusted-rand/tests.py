import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
rand_index, adjusted_rand_index = mod.rand_index, mod.adjusted_rand_index


import numpy as np
import pytest


def test_pairs_counted_by_hand():
    # Of six pairs, both put (0, 1) together, and both separate (0, 3) and (1, 3).
    a, b = np.array([0, 0, 1, 1]), np.array([5, 5, 5, 2])
    assert rand_index(a, b) == pytest.approx(3 / 6) and type(rand_index(a, b)) is float


def test_the_share_of_pairs_agrees_with_loops():
    rng = np.random.default_rng(0)
    for k, m in ((2, 3), (5, 4), (12, 2)):
        a, b = (
            rng.integers(0, k, size=30).tolist(),
            rng.integers(0, m, size=30).tolist(),
        )
        same = [
            (a[i] == a[j]) == (b[i] == b[j])
            for i, j in itertools.combinations(range(30), 2)
        ]
        assert rand_index(np.array(a), np.array(b)) == pytest.approx(
            sum(same) / len(same)
        )


def test_the_names_of_the_groups_do_not_matter():
    a = np.array(["cat", "dog", "cat", "bird", "dog"])
    b = np.array([7, -1, 7, 100, -1])
    assert (
        rand_index(a, b) == 1
        and adjusted_rand_index(a, b) == pytest.approx(1)
        and type(adjusted_rand_index(a, b)) is float
    )


def test_groups_across_each_other_are_below_chance():
    assert adjusted_rand_index(
        np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1])
    ) == pytest.approx(-0.5)


def test_one_large_group_or_all_alone():
    one, alone, two = np.zeros(6), np.arange(6), np.array([0, 0, 0, 1, 1, 1])
    assert adjusted_rand_index(one, one) == 1 and adjusted_rand_index(alone, alone) == 1
    assert adjusted_rand_index(one, two) == pytest.approx(0) and adjusted_rand_index(
        alone, two
    ) == pytest.approx(0)


def test_chance_is_the_mean_over_shuffled_labels():
    rng = np.random.default_rng(1)
    a, b = np.repeat([0, 1, 2], [5, 10, 25]), np.repeat([0, 1, 2, 3], [20, 10, 5, 5])
    mean = np.mean([adjusted_rand_index(a, rng.permutation(b)) for _ in range(2000)])
    assert (
        abs(mean) < 0.01
        and np.mean([rand_index(a, rng.permutation(b)) for _ in range(200)]) > 0.45
    )


def test_the_order_of_the_two_does_not_matter():
    rng = np.random.default_rng(2)
    a, b = rng.integers(0, 4, size=50), rng.integers(0, 9, size=50)
    assert adjusted_rand_index(a, b) == pytest.approx(adjusted_rand_index(b, a))


def test_a_million_points_are_no_problem():
    a = np.arange(1_000_000) % 1000
    b = np.where(np.arange(1_000_000) < 1000, 0, a)
    got = adjusted_rand_index(a, b)
    assert 0.99 < got < 1


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(3)
    for k in (2, 5, 40):
        a = rng.integers(0, k, size=200)
        b = np.where(rng.random(200) < 0.5, a, rng.integers(0, 6, size=200))
        assert adjusted_rand_index(a, b) == pytest.approx(
            metrics.adjusted_rand_score(a, b)
        )
        assert rand_index(a, b) == pytest.approx(metrics.rand_score(a, b))
