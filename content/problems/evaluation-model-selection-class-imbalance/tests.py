import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
stratified_folds = _module.stratified_folds


def _spread(counts):
    return counts.max() - counts.min()


def test_two_classes_that_can_be_dealt_exactly():
    labels = np.array([0, 1, 0, 0, 1, 0, 0, 0, 1])
    folds = stratified_folds(labels, 3, seed=0)
    assert folds.shape == (9,) and np.issubdtype(folds.dtype, np.integer)
    assert np.bincount(folds[labels == 0]).tolist() == [2, 2, 2]
    assert np.bincount(folds[labels == 1]).tolist() == [1, 1, 1]


def test_a_rare_class_is_in_every_part():
    labels = np.zeros(1000, dtype=int)
    labels[[3, 4, 5, 6, 7, 8, 9, 10]] = 1
    for seed in range(20):
        folds = stratified_folds(labels, 5, seed=seed)
        assert sorted(np.bincount(folds[labels == 1], minlength=5).tolist()) == [
            1,
            1,
            2,
            2,
            2,
        ]


def test_every_class_is_spread_evenly():
    rng = np.random.default_rng(1)
    labels = rng.choice(5, size=333, p=[0.5, 0.3, 0.1, 0.05, 0.05])
    folds = stratified_folds(labels, 7, seed=1)
    for c in range(5):
        assert _spread(np.bincount(folds[labels == c], minlength=7)) <= 1


def test_the_parts_are_equally_large_with_many_classes():
    # Each of the 20 classes has 7 rows, one more than 2 * 3.
    labels = np.random.default_rng(2).permutation(np.repeat(np.arange(20), 7))
    folds = stratified_folds(labels, 3, seed=2)
    assert _spread(np.bincount(folds, minlength=3)) <= 1
    for c in range(20):
        assert _spread(np.bincount(folds[labels == c], minlength=3)) <= 1


def test_labels_can_be_texts():
    labels = np.array(["ok"] * 10 + ["fraud"] * 4)
    folds = stratified_folds(labels, 4, seed=3)
    assert sorted(folds[labels == "fraud"].tolist()) == [0, 1, 2, 3]


def test_chance_decides_within_a_class():
    labels = np.repeat([0, 1], 50)
    folds = np.array([stratified_folds(labels, 5, seed=s) for s in range(400)])
    # Each row is in each part in about one of five cases.
    shares = np.array([(folds == part).mean(axis=0) for part in range(5)])
    assert np.all(np.abs(shares - 0.2) < 0.1)


def test_the_seed_decides():
    labels = np.repeat([0, 1], 50)
    first, second, other = (stratified_folds(labels, 5, seed=s) for s in (7, 7, 8))
    assert np.array_equal(first, second) and not np.array_equal(first, other)


def test_a_class_that_is_too_rare():
    labels = np.array([0] * 10 + [1] * 3)
    assert stratified_folds(labels, 3, seed=0).max() == 2
    with pytest.raises(ValueError):
        stratified_folds(labels, 4, seed=0)


def test_the_labels_stay_as_they_were():
    labels = np.array([2, 0, 1] * 4)
    stratified_folds(labels, 2, seed=0)
    assert labels.tolist() == [2, 0, 1] * 4
