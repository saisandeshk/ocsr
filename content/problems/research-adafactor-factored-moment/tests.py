import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
adafactor_step, stored = _module.adafactor_step, _module.stored


def start(g):
    return np.zeros(g.shape[0]), np.zeros(g.shape[1])


def by_hand(w, squares, g, t):
    """The same step with loops, from a full matrix of means over time that Adafactor
    does not keep."""
    n, m = g.shape
    row = [sum(squares[i]) / m for i in range(n)]
    col = [sum(squares[i][j] for i in range(n)) / n for j in range(m)]
    u = np.array(
        [
            [g[i, j] / math.sqrt(row[i] * col[j] / (sum(row) / n)) for j in range(m)]
            for i in range(n)
        ]
    )
    u = u / max(1.0, math.sqrt((u * u).sum() / (n * m)))
    return w - min(0.01, t**-0.5) * max(1e-3, math.sqrt((w * w).sum() / (n * m))) * u


def test_the_first_means_are_those_of_the_first_gradient():
    g = np.array([[1.0, 2.0, 3.0], [0.0, 4.0, 0.0]])
    _, row, col = adafactor_step(
        np.ones((2, 3)), g, np.array([9.0, 9.0]), np.array([9.0, 9.0, 9.0]), 1
    )
    assert np.allclose(row, [14 / 3, 16 / 3]) and np.allclose(col, [0.5, 10, 4.5])


def test_squares_made_of_rows_and_columns_are_guessed_exactly():
    # g = a b with signs: the guess is g squared, so u is the sign,
    # and the step is one percent of the size 2.
    g = np.outer([1.0, -10.0, 0.1], [3.0, 1.0, -7.0, 0.5])
    w, _, _ = adafactor_step(np.full((3, 4), 2.0), g, *start(g), 1)
    assert np.allclose(w, 2 - 0.02 * np.sign(g))


def test_many_steps_agree_with_a_full_matrix_of_means():
    rng = np.random.default_rng(0)
    w = rng.normal(size=(5, 3))
    mine, row, col, squares = w, *start(w), np.zeros((5, 3))
    for t in range(1, 8):
        g = rng.normal(size=(5, 3)) * rng.uniform(0.1, 3, size=(5, 1))
        beta = 1 - t**-0.8
        squares = beta * squares + (1 - beta) * g**2
        mine = by_hand(mine, squares, g, t)
        w, row, col = adafactor_step(w, g, row, col, t)
        assert (
            np.allclose(w, mine)
            and np.allclose(row, squares.mean(axis=1))
            and np.allclose(col, squares.mean(axis=0))
        )


def test_a_sudden_large_gradient_makes_no_large_step():
    w, small = np.ones((4, 6)), np.full((4, 6), 1e-3)
    new, _, _ = adafactor_step(
        w, np.full((4, 6), 1e3), (small**2).mean(axis=1), (small**2).mean(axis=0), 50
    )
    assert np.allclose(new, 1 - 0.01)


def test_a_small_update_is_not_made_larger():
    # The means are 4 everywhere before the step, and hardly change:
    # u is a bit above 1/2.
    g, t = np.ones((2, 3)), 10_000
    new, row, _ = adafactor_step(
        np.ones((2, 3)), g, np.full(2, 4.0), np.full(3, 4.0), t
    )
    assert np.allclose(row, 4 - 3 * t**-0.8) and np.allclose(
        new, 1 - 0.01 / np.sqrt(4 - 3 * t**-0.8)
    )


def test_the_rate_falls_late_and_weights_of_zero_can_start():
    g = np.outer([1.0, 2.0], [1.0, 1.0, 3.0])
    means = (g**2).mean(axis=1), (g**2).mean(axis=0)
    late, _, _ = adafactor_step(np.full((2, 3), 5.0), g, *means, 40_000)
    assert np.allclose(late, 5 - 5 * 0.005)
    first, _, _ = adafactor_step(np.zeros((2, 3)), g, *start(g), 1)
    assert np.allclose(first, -0.01 * 0.001)


def test_a_gradient_of_zeros_changes_nothing():
    w = np.arange(6.0).reshape(2, 3)
    new, row, col = adafactor_step(w, np.zeros((2, 3)), *start(w), 1)
    assert np.allclose(new, w) and np.isfinite(row).all() and np.isfinite(col).all()


def test_the_memory_of_matrices_and_vectors():
    assert stored([]) == (0, 0) and stored([(1000, 10)]) == (10_000, 1010)
    assert stored([(4, 5), (7,), (1, 3)]) == (30, 20)
    assert all(type(n) is int for n in stored([(4, 5), (7,)]))


def test_what_is_passed_in_stays():
    w, g, row, col = np.ones((2, 3)), np.full((2, 3), 2.0), np.ones(2), np.ones(3)
    adafactor_step(w, g, row, col, 5)
    assert (w == 1).all() and (g == 2).all() and (row == 1).all() and (col == 1).all()
