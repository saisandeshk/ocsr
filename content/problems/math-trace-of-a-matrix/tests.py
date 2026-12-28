import time
import tracemalloc

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
trace_of_product, parameters_in_use = mod.trace_of_product, mod.parameters_in_use


def test_a_small_product_by_hand():
    A, B = (
        np.array([[1.0, 2.0, 0.0], [0.0, 1.0, 3.0]]),
        np.array([[1.0, 5.0], [1.0, 1.0], [4.0, 2.0]]),
    )
    # The product has 3 and 7 on its diagonal.
    assert trace_of_product(A, B) == 10


def test_it_agrees_with_the_full_product():
    rng = np.random.default_rng(1)
    A, B = rng.normal(size=(7, 4)), rng.normal(size=(4, 7))
    assert trace_of_product(A, B) == pytest.approx(
        np.trace(A @ B)
    ) and trace_of_product(B, A) == pytest.approx(np.trace(A @ B))


def test_large_matrices_need_little_memory():
    rng = np.random.default_rng(2)
    A, B, X = (
        rng.normal(size=(20_000, 6)),
        rng.normal(size=(6, 20_000)),
        rng.normal(size=(20_000, 6)),
    )
    tracemalloc.start()
    start = time.thread_time()
    trace_of_product(A, B)
    parameters_in_use(X, 1.0)
    took, (_, most) = time.thread_time() - start, tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert most < 50e6 and took < 1


def test_without_a_penalty_all_weights_are_used():
    X = np.random.default_rng(3).normal(size=(40, 6))
    assert parameters_in_use(X, 0) == pytest.approx(6)


def test_it_is_the_trace_of_the_matrix_that_predicts():
    X = np.random.default_rng(4).normal(size=(30, 5))
    for penalty in (0.5, 20.0):
        H = X @ np.linalg.inv(X.T @ X + penalty * np.eye(5)) @ X.T
        assert parameters_in_use(X, penalty) == pytest.approx(np.trace(H))


def test_each_direction_keeps_its_share():
    # Two columns with the squared lengths 9 and 1, at a right angle to each other.
    X = np.array([[3.0, 0.0], [0.0, 1.0], [0.0, 0.0]])
    assert parameters_in_use(X, 3.0) == pytest.approx(9 / 12 + 1 / 4)


def test_a_larger_penalty_uses_fewer():
    X = np.random.default_rng(5).normal(size=(50, 8))
    used = [parameters_in_use(X, p) for p in (0, 1, 10, 100, 1e9)]
    assert used == sorted(used, reverse=True) and used[-1] == pytest.approx(0, abs=1e-4)
