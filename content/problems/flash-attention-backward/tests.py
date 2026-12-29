import tracemalloc

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
flash_forward, flash_backward = mod.flash_forward, mod.flash_backward


def whole(Q, K, V):
    """Output, logarithm of the sum and all weights, with the full matrix."""
    S = np.where(np.tri(len(Q), dtype=bool), Q @ K.T / np.sqrt(Q.shape[1]), -np.inf)
    m = S.max(axis=1, keepdims=True)
    E = np.exp(S - m)
    total = E.sum(axis=1, keepdims=True)
    return E / total @ V, (m + np.log(total))[:, 0], E / total


def data(n, d=5, v=3, seed=0, scale=1.0):
    rng = np.random.default_rng(seed)
    sizes = ((n, d), (n, d), (n, v), (n, v))
    Q, K, V, dO = (rng.normal(size=s) for s in sizes)
    return scale * Q, K, V, dO


def both(Q, K, V, dO, block):
    O, L = flash_forward(Q, K, V, block)
    return flash_backward(Q, K, V, O, L, dO, block)


def close(a, b, tolerance=1e-10):
    assert a.shape == b.shape
    np.testing.assert_allclose(a, b, rtol=0, atol=tolerance)


def test_forward_with_one_block_is_ordinary_attention():
    Q, K, V, _ = data(6)
    O, L = flash_forward(Q, K, V, block=6)
    right = whole(Q, K, V)
    close(O, right[0])
    close(L, right[1])
    close(O[0], V[0])


@pytest.mark.parametrize("block", [1, 2, 4, 7, 100])
def test_forward_does_not_depend_on_the_size_of_the_blocks(block):
    Q, K, V, _ = data(11, seed=1)
    O, L = flash_forward(Q, K, V, block)
    close(O, whole(Q, K, V)[0])
    close(L, whole(Q, K, V)[1])


def test_forward_with_very_large_scores():
    Q, K, V, _ = data(9, seed=2, scale=5000.0)
    with np.errstate(over="raise", invalid="raise"):
        O, L = flash_forward(Q, K, V, block=2)
    assert abs(whole(Q, K, V)[1]).max() > 1000
    close(O, whole(Q, K, V)[0])
    close(L / 1000, whole(Q, K, V)[1] / 1000)


def test_the_gradient_at_the_values():
    Q, K, V, dO = data(10, seed=3)
    P = whole(Q, K, V)[2]
    close(both(Q, K, V, dO, 4)[2], P.T @ dO)


@pytest.mark.parametrize("block", [1, 3, 5, 10, 64])
def test_all_gradients_agree_with_small_changes(block):
    Q, K, V, dO = data(10, seed=4)
    got = both(Q, K, V, dO, block)
    for x, slope in zip((Q, K, V), got):
        right = np.zeros_like(x)
        for i in np.ndindex(x.shape):
            kept = x[i]
            x[i] = kept + 1e-5
            above = (whole(Q, K, V)[0] * dO).sum()
            x[i] = kept - 1e-5
            right[i] = (above - (whole(Q, K, V)[0] * dO).sum()) / 2e-5
            x[i] = kept
        close(slope, right, 1e-8)


def test_gradients_are_right_when_the_scores_are_large():
    Q, K, V, dO = data(12, seed=5)
    Q[:, 0] = K[:, 0] = 60
    P = whole(Q, K, V)[2]
    assert (Q @ K.T).min() / np.sqrt(5) > 1000
    dP = dO @ V.T
    dS = P * (dP - (P * dP).sum(axis=1, keepdims=True)) / np.sqrt(5)
    dQ, dK, _ = both(Q, K, V, dO, 5)
    assert abs(dS.T @ Q).max() > 1
    close(dQ, dS @ K)
    close(dK, dS.T @ Q, 1e-7)


def test_nothing_that_is_passed_in_is_changed():
    arrays = data(8, seed=6)
    before = [x.copy() for x in arrays]
    both(*arrays, 3)
    assert all((x == y).all() for x, y in zip(arrays, before))


def test_the_full_matrix_is_never_there():
    Q, K, V, dO = data(2000, d=8, v=8, seed=7)
    tracemalloc.start()
    try:
        both(Q, K, V, dO, 50)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 4_000_000 < 2000 * 2000 * 8
