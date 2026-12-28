from itertools import combinations
from math import comb

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
run = _module.run
by_length = _module.by_length


def test_the_blocks_run_in_order():
    x = np.array([1.0, 2.0])
    assert np.allclose(run(x, [lambda h: h * h, lambda h: h + 1]), [5, 13])
    assert np.allclose(run(x, [lambda h: h + 1, lambda h: h * h]), [12, 30])


def test_no_blocks_at_all():
    x = np.array([3.0, 4.0])
    assert np.array_equal(run(x, []), x) and np.array_equal(by_length(x, []), [[3, 4]])


def test_three_numbers_multiplied_out():
    # (1 + 2)(1 + 3)(1 + 5) = 1 + (2 + 3 + 5) + (6 + 10 + 15) + 30
    got = by_length(np.array([1.0]), [np.array([[a]]) for a in (2.0, 3.0, 5.0)])
    assert np.allclose(got, [[1], [10], [31], [30]])


def test_agrees_with_every_single_path():
    rng = np.random.default_rng(0)
    x, matrices = rng.normal(size=3), [rng.normal(size=(3, 3)) for _ in range(6)]
    got = by_length(x, matrices)
    assert got.shape == (7, 3)
    for k in range(7):
        total = np.zeros(3)
        for path in combinations(matrices, k):
            h = x
            for A in path:
                h = A @ h
            total += h
        assert np.allclose(got[k], total), k


def test_all_paths_together_are_the_result():
    rng = np.random.default_rng(1)
    x, matrices = rng.normal(size=4), [rng.normal(size=(4, 4)) / 4 for _ in range(20)]
    assert np.allclose(
        by_length(x, matrices).sum(axis=0),
        run(x, [lambda h, A=A: A @ h for A in matrices]),
    )


def test_the_number_of_paths_of_each_length():
    got = by_length(np.array([1.0]), [np.eye(1)] * 60)
    assert np.allclose(got[:, 0], [comb(60, k) for k in range(61)], rtol=1e-12)


def test_a_block_that_does_nothing_can_be_left_out():
    x = np.array([[1.0, -2.0], [0.5, 3.0]])
    assert np.array_equal(run(x, [np.zeros_like, np.zeros_like]), x)


def test_nothing_is_changed():
    x, A = np.array([1.0, 2.0]), np.array([[0.0, 1.0], [1.0, 0.0]])
    assert np.allclose(run(x, [lambda h: h, lambda h: h]), [4, 8])
    by_length(x, [A, A])
    assert x.tolist() == [1, 2] and A.tolist() == [[0, 1], [1, 0]]
