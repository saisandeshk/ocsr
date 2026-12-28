import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
leaf_numbers, fit = mod.leaf_numbers, mod.fit


def test_the_first_split_is_the_lowest_digit():
    X = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 1.0, 1.0],
            [0.0, 0.0, 0.0],
        ]
    )
    assert leaf_numbers(X, [(0, 0.5), (1, 0.5), (2, 0.5)]).tolist() == [1, 2, 4, 7, 0]
    assert leaf_numbers(X, [(2, 0.5), (0, 0.5)]).tolist() == [2, 0, 1, 3, 0]


def test_a_value_on_the_threshold_is_not_above_it():
    assert leaf_numbers(np.array([[2.0], [2.1]]), [(0, 2.0)]).tolist() == [0, 1]
    assert leaf_numbers(np.array([[2.0]]), []).tolist() == [0]


def test_one_split_finds_the_jump():
    X = np.array([[1.0], [2.0], [4.0], [8.0]])
    splits, values = fit(X, np.array([0.0, 0.0, 5.0, 7.0]), 1)
    assert splits == [(0, 3.0)] and values.tolist() == [0, 6]


def test_the_best_split_for_all_leaves_together():
    # After the first cut on column 0, column 1 helps in both halves and column
    # 2 only in one.
    X = np.array(
        [[a, b, c] for a in (0.0, 1.0) for b in (0.0, 1.0) for c in (0.0, 1.0)]
    )
    y = 100 * X[:, 0] + 10 * X[:, 1] + 13 * X[:, 0] * X[:, 2]
    splits, values = fit(X, y, 2)
    assert splits == [(0, 0.5), (1, 0.5)] and values == pytest.approx(
        [0, 106.5, 10, 116.5]
    )


def test_no_other_single_split_is_better():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(40, 3)), rng.normal(size=40)
    splits, values = fit(X, y, 1)
    error = np.sum((y - values[leaf_numbers(X, splits)]) ** 2)
    for f in range(3):
        for t in X[:, f]:
            side = X[:, f] > t
            if side.any():
                other = np.where(side, y[side].mean(), y[~side].mean())
                assert error <= np.sum((y - other) ** 2) + 1e-9


def test_equal_splits_take_the_first():
    X = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]])
    # Cutting off the first row or the last one is equally good.
    assert fit(X, np.array([1.0, 0.0, 1.0]), 1)[0] == [(0, 0.5)]
    assert fit(X[:, ::-1] * [1, -1], np.array([0.0, 0.0, 3.0]), 1)[0] == [(0, 1.5)]


def test_leaves_without_rows_have_the_value_zero():
    X = np.array([[0.0], [1.0], [2.0]])
    splits, values = fit(X, np.array([1.0, 5.0, 9.0]), 2)
    leaves = leaf_numbers(X, splits)
    assert values.shape == (4,) and sorted(set(range(4)) - set(leaves.tolist())) == [
        i for i in range(4) if values[i] == 0
    ]
    assert values[leaves] == pytest.approx([1, 5, 9])


def test_deeper_trees_fit_better():
    rng = np.random.default_rng(2)
    X = rng.uniform(size=(120, 4))
    y = np.sin(6 * X[:, 0]) + X[:, 2]
    errors = []
    for depth in (1, 2, 3):
        splits, values = fit(X, y, depth)
        errors.append(np.sum((y - values[leaf_numbers(X, splits)]) ** 2))
        assert len(splits) == depth and len(values) == 2**depth
    assert errors[0] > errors[1] > errors[2]
