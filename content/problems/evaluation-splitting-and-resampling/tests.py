import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
train_test_split, k_fold_split = _module.train_test_split, _module.k_fold_split


def test_the_sizes_of_a_split():
    X, y = np.zeros((50, 3)), np.zeros(50)
    a, b, c, d = train_test_split(X, y, 0.2, seed=0)
    assert (
        a.shape == (40, 3)
        and b.shape == (10, 3)
        and c.shape == (40,)
        and d.shape == (10,)
    )


def test_every_row_keeps_its_label():
    y = np.arange(30)
    X = np.column_stack([y * 10, y * 100])
    train, test, train_y, test_y = train_test_split(X, y, 0.3, seed=1)
    assert np.array_equal(train[:, 0], train_y * 10) and np.array_equal(
        test[:, 1], test_y * 100
    )
    assert sorted([*train_y, *test_y]) == list(range(30))


def test_sorted_data_is_shuffled():
    y = np.repeat([0, 1], 100)
    test = train_test_split(y[:, None], y, 0.25, seed=2)[3]
    assert 10 < test.sum() < 40


def test_the_test_rows_come_first():
    order = np.random.default_rng(5).permutation(9)
    train, test, _, _ = train_test_split(
        np.arange(9)[:, None], np.arange(9), 0.3, seed=5
    )
    assert (
        test.ravel().tolist() == order[:3].tolist()
        and train.ravel().tolist() == order[3:].tolist()
    )


def test_every_row_is_tested_once():
    folds = k_fold_split(23, 5, seed=3)
    assert len(folds) == 5
    assert sorted(np.concatenate([test for _, test in folds]).tolist()) == list(
        range(23)
    )
    assert [len(test) for _, test in folds] == [5, 5, 5, 4, 4]


def test_nobody_learns_from_the_test_rows():
    for train, test in k_fold_split(23, 5, seed=4):
        assert sorted([*train.tolist(), *test.tolist()]) == list(range(23))


def test_the_pieces_stand_in_their_order():
    order = np.random.default_rng(6).permutation(7)
    folds = k_fold_split(7, 3, seed=6)
    pieces = order[:3], order[3:5], order[5:]
    for i, (train, test) in enumerate(folds):
        assert np.array_equal(test, pieces[i])
        assert np.array_equal(
            train, np.concatenate([p for j, p in enumerate(pieces) if j != i])
        )


def test_as_many_parts_as_rows():
    folds = k_fold_split(4, 4, seed=7)
    assert [len(test) for _, test in folds] == [1] * 4 and [
        len(train) for train, _ in folds
    ] == [3] * 4


def test_the_seed_decides():
    first, second, other = (
        k_fold_split(40, 4, seed=s)[0][1].tolist() for s in (1, 1, 2)
    )
    assert first == second and first != other


def test_impossible_numbers_of_parts():
    for k in (0, 1, 6):
        with pytest.raises(ValueError):
            k_fold_split(5, k)


def test_the_arrays_stay_as_they_were():
    X, y = np.arange(12).reshape(6, 2), np.arange(6)
    train_test_split(X, y, 0.5, seed=8)
    assert np.array_equal(X, np.arange(12).reshape(6, 2)) and np.array_equal(
        y, np.arange(6)
    )
