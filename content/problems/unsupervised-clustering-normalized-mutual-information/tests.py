import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
nmi, chance_level, above_chance = mod.nmi, mod.chance_level, mod.above_chance


import numpy as np
import pytest


def by_hand(a, b):
    def h(values):
        return -sum(
            values.count(v) / len(values) * math.log(values.count(v) / len(values))
            for v in set(values)
        )

    return (h(a) + h(b) - h(list(zip(a, b)))) / ((h(a) + h(b)) / 2)


def test_the_same_groups_under_other_names():
    got = nmi(np.array(["x", "x", "y", "z"]), np.array([3, 3, 1, 2]))
    assert got == pytest.approx(1) and type(got) is float


def test_groups_across_each_other_share_nothing():
    assert nmi(np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1])) == pytest.approx(
        0, abs=1e-12
    )


def test_random_labels_agree_with_a_dictionary():
    rng = np.random.default_rng(0)
    for k, m in ((2, 3), (6, 4), (20, 2)):
        a, b = (
            rng.integers(0, k, size=40).tolist(),
            rng.integers(0, m, size=40).tolist(),
        )
        assert nmi(np.array(a), np.array(b)) == pytest.approx(by_hand(a, b))


def test_a_single_cluster_on_one_or_both_sides():
    one = np.zeros(4)
    assert nmi(one, one) == 1 and nmi(one, np.array([0, 0, 1, 1])) == 0


def test_rounding_stays_between_zero_and_one():
    rng = np.random.default_rng(1)
    for _ in range(200):
        a = rng.integers(0, 7, size=30)
        assert 0 <= nmi(a, a) <= 1 and 0 <= nmi(a, np.zeros(30)) <= 1


def test_more_random_clusters_get_a_better_score():
    rng = np.random.default_rng(2)
    truth = np.repeat(np.arange(8), 10)
    scores = [
        np.mean([nmi(truth, rng.integers(0, k, size=80)) for _ in range(20)])
        for k in (2, 8, 40)
    ]
    scores.append(nmi(truth, np.arange(80)))
    assert scores == sorted(scores) and scores[0] < 0.05 and scores[-1] > 0.6


def test_the_chance_level_shuffles_the_second_labeling():
    a, b = np.repeat([0, 1, 2], 6), np.repeat([0, 1], 9)
    rng = np.random.default_rng(3)
    want = np.mean([nmi(a, rng.permutation(b)) for _ in range(5)])
    assert chance_level(a, b, 5, np.random.default_rng(3)) == pytest.approx(want)
    assert b.tolist() == [0] * 9 + [1] * 9


def test_above_chance_only_knowledge_is_left():
    rng = np.random.default_rng(4)
    truth = np.repeat(np.arange(8), 10)
    assert above_chance(truth, truth[::-1], 50, rng) == pytest.approx(1)
    assert above_chance(truth, np.arange(80), 50, rng) == pytest.approx(0, abs=1e-9)
    luck = [
        above_chance(truth, rng.integers(0, 40, size=80), 50, rng) for _ in range(20)
    ]
    assert abs(np.mean(luck)) < 0.04


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(5)
    a = rng.integers(0, 5, size=120)
    b = np.where(rng.random(120) < 0.5, a, rng.integers(0, 9, size=120))
    assert nmi(a, b) == pytest.approx(metrics.normalized_mutual_info_score(a, b))
    assert above_chance(a, b, 300, rng) == pytest.approx(
        metrics.adjusted_mutual_info_score(a, b), abs=0.01
    )


def test_nothing_is_left_if_chance_is_perfect_already():
    alone = np.arange(5)
    assert above_chance(alone, alone, 3, np.random.default_rng(6)) == 0
