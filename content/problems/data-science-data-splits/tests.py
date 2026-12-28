import numpy as np
import pytest

from _load import load_solution

group_folds = load_solution(__file__).group_folds


def test_every_group_stays_together():
    rng = np.random.default_rng(0)
    groups = rng.integers(0, 40, 500)
    fold = group_folds(groups, 5)
    assert fold.shape == (500,) and set(fold.tolist()) == set(range(5))
    assert all(len(set(fold[groups == g].tolist())) == 1 for g in range(40))


def test_the_folds_have_about_the_same_number_of_rows():
    rng = np.random.default_rng(1)
    groups = rng.integers(0, 60, 900)
    assert np.ptp(np.bincount(group_folds(groups, 6))) <= 15


def test_the_largest_groups_are_placed_first():
    # Sizes 4, 3, 2, 1: to 0, to 1, to 1 would be 5,
    # so "c" goes to the emptier one, then "d".
    groups = np.array(list("dccbbbaaaa"))
    assert group_folds(groups, 2).tolist() == [0, 1, 1, 1, 1, 1, 0, 0, 0, 0]


def test_rows_are_counted_and_not_groups():
    groups = np.array(["big"] * 10 + list("abcdefghij"))
    fold = group_folds(groups, 2)
    assert np.bincount(fold).tolist() == [10, 10] and set(fold[10:].tolist()) == {1}


def test_ties_go_to_the_first():
    assert group_folds(np.array([5, 3, 9, 5, 3, 9]), 3).tolist() == [0, 1, 2, 0, 1, 2]
    assert group_folds(np.array(["z", "y", "x", "w"]), 2).tolist() == [0, 1, 0, 1]


def test_the_rows_of_a_group_may_be_scattered():
    assert group_folds(np.array(["a", "b", "a", "c", "a", "b"]), 2).tolist() == [
        0,
        1,
        0,
        1,
        0,
        1,
    ]


def test_too_few_groups_are_refused():
    with pytest.raises(ValueError):
        group_folds(np.array([1, 1, 2, 2, 2]), 3)
