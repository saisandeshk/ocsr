import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
lora_forward, lora_forward_many = _module.lora_forward, _module.lora_forward_many


def _random(N=6, K=4, inputs=5, outputs=3, r=2, seed=0):
    """x, W, As, Bs, scales."""
    rng = np.random.default_rng(seed)
    shapes = ((N, inputs), (outputs, inputs), (K, r, inputs), (K, outputs, r), K)
    return [rng.normal(size=shape) for shape in shapes]


def test_one_adapter_by_hand():
    # The frozen layer gives 3. The side path: 1 - 2 = -1, times 4, times 1/2.
    got = lora_forward(
        np.array([[1.0, 2]]),
        np.array([[1.0, 1]]),
        np.array([[1.0, -1]]),
        np.array([[4.0]]),
        0.5,
    )
    assert np.allclose(got, [[1]])


def test_one_adapter_as_one_matrix():
    x, W, As, Bs, _ = _random(seed=1)
    assert np.allclose(
        lora_forward(x, W, As[0], Bs[0], 0.7), x @ (W + 0.7 * Bs[0] @ As[0]).T
    )


def test_every_row_gets_its_own_adapter():
    x, W, As, Bs, scales = _random(seed=2)
    which = np.array([2, 0, 3, 3, 1, 2])
    want = [
        lora_forward(x[i : i + 1], W, As[k], Bs[k], scales[k])[0]
        for i, k in enumerate(which)
    ]
    got = lora_forward_many(x, W, As, Bs, scales, which)
    assert got.shape == (6, 3)
    assert np.allclose(got, want)


def test_minus_one_is_the_plain_model():
    x, W, As, Bs, scales = _random(seed=3)
    got = lora_forward_many(x, W, As, Bs, scales, np.array([-1, 0, -1, 3, -1, 1]))
    plain = x @ W.T
    assert np.allclose(got[[0, 2, 4]], plain[[0, 2, 4]])
    assert not np.any(np.isclose(got[[1, 3, 5]], plain[[1, 3, 5]]))


def test_no_row_depends_on_its_neighbors():
    x, W, As, Bs, scales = _random(seed=4)
    which = np.array([0, 1, 2, 3, 0, -1])
    together = lora_forward_many(x, W, As, Bs, scales, which)
    order = np.array([5, 3, 1, 0, 2, 4])
    assert np.allclose(
        lora_forward_many(x[order], W, As, Bs, scales, which[order]), together[order]
    )


def test_there_is_no_loop():
    tree = ast.parse(Path(_module.__file__).read_text())
    assert not any(
        isinstance(node, (ast.For, ast.While, ast.comprehension))
        for node in ast.walk(tree)
    )


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=5), np.array([0, -1, 1, 2, 3, -1])]
    before = [a.copy() for a in arrays]
    lora_forward_many(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
