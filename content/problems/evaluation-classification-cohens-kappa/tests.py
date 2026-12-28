import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
kappa, weighted_kappa = mod.kappa, mod.weighted_kappa


def test_eight_rows_by_hand():
    a, b = np.array([0, 0, 0, 0, 1, 1, 1, 1]), np.array([0, 0, 0, 1, 1, 1, 0, 0])
    # Agreement 5/8. Chance: 1/2 * 5/8 + 1/2 * 3/8 = 1/2.
    assert kappa(a, b) == pytest.approx(0.25) and type(kappa(a, b)) is float


def test_perfect_agreement_with_words():
    a = np.array(["good", "bad", "good", "odd"])
    assert kappa(a, a.copy()) == pytest.approx(1)


def test_agreement_on_the_frequent_label_only():
    a, b = np.zeros(100, dtype=int), np.zeros(100, dtype=int)
    a[:5], b[5:10] = 1, 1
    assert kappa(a, b) == pytest.approx((0.9 - 0.905) / 0.095)


def test_people_who_never_use_the_same_labels():
    assert kappa(np.array([1, 1, 2]), np.array([3, 4, 3])) == pytest.approx(0)


def test_only_one_label_on_both_sides():
    ones = np.ones(5)
    assert kappa(ones, ones) == 1 and weighted_kappa(ones, ones) == 1
    assert kappa(ones, 2 * ones) == 0


def test_large_differences_count_more():
    a = np.array([1, 2, 3, 4, 5])
    near, far = np.array([1, 2, 3, 4, 4]), np.array([1, 2, 3, 4, 1])
    assert kappa(a, near) == pytest.approx(kappa(a, far), abs=0.02)
    assert weighted_kappa(a, near) > 0.9 > 0.2 > weighted_kappa(a, far)


def test_the_weighted_kappa_with_a_table():
    rng = np.random.default_rng(0)
    a = rng.integers(1, 6, size=50)
    b = np.clip(a + rng.integers(-1, 2, size=50), 1, 5)
    grades = range(1, 6)
    chance = sum(
        np.mean(a == i) * np.mean(b == j) * (i - j) ** 2 for i in grades for j in grades
    )
    got = weighted_kappa(a, b)
    assert (
        got == pytest.approx(1 - np.mean((a - b) ** 2) / chance) and type(got) is float
    )


def test_chance_is_what_shuffling_gives():
    rng = np.random.default_rng(1)
    a, b = (
        rng.choice(3, size=200, p=[0.8, 0.15, 0.05]),
        rng.choice(3, size=200, p=[0.7, 0.2, 0.1]),
    )
    assert abs(np.mean([kappa(a, rng.permutation(b)) for _ in range(300)])) < 0.01
    assert (
        abs(np.mean([weighted_kappa(a, rng.permutation(b)) for _ in range(300)])) < 0.01
    )


def test_small_whole_numbers_do_not_wrap_around():
    a, b = (
        np.array([0, 200, 100], dtype=np.uint8),
        np.array([10, 190, 100], dtype=np.uint8),
    )
    assert weighted_kappa(a, b) == pytest.approx(
        weighted_kappa(a.astype(float), b.astype(float))
    )


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(2)
    a = rng.integers(0, 4, size=80)
    b = np.where(rng.random(80) < 0.6, a, rng.integers(0, 4, size=80))
    assert kappa(a, b) == pytest.approx(metrics.cohen_kappa_score(a, b))
    assert weighted_kappa(a, b) == pytest.approx(
        metrics.cohen_kappa_score(a, b, weights="quadratic")
    )
