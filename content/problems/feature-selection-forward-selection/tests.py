import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
r_squared, forward_selection, best_subset = (
    mod.r_squared,
    mod.forward_selection,
    mod.best_subset,
)


def trap(seed, N=80):
    """y is the sum of columns 1 and 3. Column 0 is that sum with noise."""
    X = np.random.default_rng(seed).normal(size=(N, 5))
    y = X[:, 1] + X[:, 3]
    X[:, 0] = y + 0.4 * X[:, 0]
    return X, y


def test_a_perfect_line_and_no_column_at_all():
    x = np.array([[1.0], [2.0], [4.0]])
    assert (
        r_squared(x, 3 * x[:, 0] - 7) == pytest.approx(1.0)
        and type(r_squared(x, x[:, 0])) is float
    )
    assert r_squared(np.zeros((3, 0)), x[:, 0]) == pytest.approx(0.0)


def test_one_column_gives_the_squared_correlation():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(2, 30))
    assert r_squared(x[:, None], y + x + 5) == pytest.approx(
        np.corrcoef(x, y + x)[0, 1] ** 2
    )


def test_the_columns_come_in_the_order_of_their_use():
    Q = np.linalg.qr(np.random.default_rng(1).normal(size=(40, 5)) - 0)[0]
    Q = Q - Q.mean(axis=0)
    got = forward_selection(Q, 5 * Q[:, 2] + 3 * Q[:, 4] + 1 * Q[:, 0], 3)
    assert got == [2, 4, 0] and all(type(j) is int for j in got)


def test_greedy_walks_into_the_trap():
    X, y = trap(2)
    chosen = forward_selection(X, y, 3)
    assert chosen[0] == 0 and sorted(chosen) == [0, 1, 3]
    assert best_subset(X, y, 2) == [1, 3] and r_squared(X[:, chosen[:2]], y) < 0.98


def test_each_step_is_the_best_one_at_that_time():
    rng = np.random.default_rng(3)
    X, y = rng.normal(size=(30, 7)), rng.normal(size=30)
    chosen = forward_selection(X, y, 5)
    assert len(set(chosen)) == 5
    for n in range(5):
        others = [
            r_squared(X[:, chosen[:n] + [j]], y)
            for j in range(7)
            if j not in chosen[:n]
        ]
        assert r_squared(X[:, chosen[: n + 1]], y) == pytest.approx(max(others))


def test_no_set_is_better_than_the_best_subset():
    rng = np.random.default_rng(4)
    X, y = rng.normal(size=(25, 6)), rng.normal(size=25)
    for k in (1, 2, 4, 6):
        best = r_squared(X[:, best_subset(X, y, k)], y)
        random = [
            r_squared(X[:, rng.choice(6, size=k, replace=False)], y) for _ in range(60)
        ]
        assert (
            best >= max(random) - 1e-12
            and best >= r_squared(X[:, forward_selection(X, y, k)], y) - 1e-12
        )


def test_equal_columns_give_the_smallest_number():
    x = np.random.default_rng(5).normal(size=(20, 2))
    X = np.column_stack([x[:, 0], x[:, 1], x[:, 1], x[:, 0]])
    assert forward_selection(X, x[:, 1], 1) == [1] and best_subset(X, x[:, 0], 1) == [0]
    assert best_subset(X, x[:, 0] + x[:, 1], 2) == [0, 1]


def test_selected_noise_looks_like_knowledge():
    rng = np.random.default_rng(6)
    X, y = rng.normal(size=(30, 60)), rng.normal(size=30)
    chosen = forward_selection(X, y, 6)
    assert r_squared(X[:, chosen], y) > 0.6 > 0.45 > r_squared(X[:, :6], y)


def test_the_table_stays_as_it_is():
    X, y = trap(7)
    copies = X.copy(), y.copy()
    forward_selection(X, y, 2)
    best_subset(X, y, 2)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
