import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
lora_forward, lora_backward = _module.lora_forward, _module.lora_backward


def _random(N=5, inputs=4, outputs=3, rank=2, seed=0):
    """x, W, b, A, B."""
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=s)
        for s in (
            (N, inputs),
            (outputs, inputs),
            outputs,
            (rank, inputs),
            (outputs, rank),
        )
    ]


def test_an_output_by_hand():
    # The frozen part gives 1 + 2 + 10 = 13.
    # The side path: 3 * 1 - 2 = 1, times 5, times 6 / 1.
    x, W, b = np.array([[1.0, 2]]), np.array([[1.0, 1]]), np.array([10.0])
    y, _ = lora_forward(x, W, b, np.array([[3.0, -1]]), np.array([[5.0]]), 6, 1)
    assert np.allclose(y, [[43]])


def test_the_layer_as_one_matrix():
    x, W, b, A, B = _random(seed=1)
    y, _ = lora_forward(x, W, b, A, B, 8, 2)
    assert y.shape == (5, 3)
    assert np.allclose(y, x @ (W + 4 * B @ A).T + b)


def test_with_B_at_zero_the_layer_is_unchanged_and_can_still_learn():
    x, W, b, A, B = _random(seed=2)
    B = np.zeros_like(B)
    y, cache = lora_forward(x, W, b, A, B, 8, 2)
    assert np.allclose(y, x @ W.T + b)
    grad_A, grad_B = lora_backward(np.ones_like(y), cache, B, 8, 2)
    assert np.all(grad_A == 0) and np.all(grad_B != 0)


def test_the_gradients_by_finite_differences():
    x, W, b, A, B = _random(seed=3)
    weights = np.random.default_rng(30).normal(size=(5, 3))
    y, cache = lora_forward(x, W, b, A, B, 3, 2)
    grads = lora_backward(weights, cache, B, 3, 2)
    for matrix, grad in zip((A, B), grads):
        assert grad.shape == matrix.shape
        for place in np.ndindex(matrix.shape):
            keep, values = matrix[place], []
            for step in (1e-6, -1e-6):
                matrix[place] = keep + step
                values.append((lora_forward(x, W, b, A, B, 3, 2)[0] * weights).sum())
            matrix[place] = keep
            assert np.isclose(grad[place], (values[0] - values[1]) / 2e-6, atol=1e-6)


def test_the_large_product_is_never_built():
    x, W, b, A, B = _random(N=4, inputs=1200, outputs=1000, rank=2, seed=4)
    tracemalloc.start()
    y, cache = lora_forward(x, W, b, A, B, 2, 2)
    lora_backward(y, cache, B, 2, 2)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < W.nbytes / 10, (
        "an array about as large as the frozen matrix was built"
    )


def test_training_the_two_matrices_reaches_the_target():
    # The target layer differs from the frozen one by a matrix of rank 1,
    # so rank 1 is enough.
    rng = np.random.default_rng(5)
    x, W, b = rng.normal(size=(50, 4)), rng.normal(size=(3, 4)), np.zeros(3)
    target = x @ (W + np.outer([1.0, -1, 0.5], [0.5, 0, 1, -1])).T
    A, B = rng.normal(size=(1, 4)), np.zeros((3, 1))
    for _ in range(400):
        y, cache = lora_forward(x, W, b, A, B, 1, 1)
        grad_A, grad_B = lora_backward((y - target) / 50, cache, B, 1, 1)
        A, B = A - 0.2 * grad_A, B - 0.2 * grad_B
    assert np.allclose(y, target, atol=1e-3)


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=6)
    before = [a.copy() for a in arrays]
    y, cache = lora_forward(*arrays, 4, 2)
    grad = np.ones_like(y)
    lora_backward(grad, cache, arrays[-1], 4, 2)
    assert np.all(grad == 1)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
