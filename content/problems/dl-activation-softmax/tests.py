import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
softmax_forward, softmax_backward = _module.softmax_forward, _module.softmax_backward


def jacobian(p):
    """The whole table of slopes for one row: row i is the output,
    column j the input."""
    return np.diag(p) - np.outer(p, p)


def test_a_row_by_hand():
    # exp of 0, log 2 and log 5 is 1, 2 and 5, and their sum is 8.
    assert np.allclose(
        softmax_forward(np.array([[0.0, np.log(2), np.log(5)]])),
        [[1 / 8, 2 / 8, 5 / 8]],
    )


def test_large_scores_do_not_overflow():
    with np.errstate(over="raise", invalid="raise"):
        got = softmax_forward(np.array([[1000.0, 1000.0], [-1000.0, 0.0]]))
    assert np.allclose(got, [[0.5, 0.5], [0, 1]])


def test_a_gradient_by_hand():
    # The mean of g is 1/2 * 1 + 1/4 * 0 + 1/4 * 2 = 1.
    got = softmax_backward(np.array([[1.0, 0.0, 2.0]]), np.array([[0.5, 0.25, 0.25]]))
    assert np.allclose(got, [[0, -0.25, 0.25]])


def test_a_gradient_is_the_table_times_the_gradient_of_the_output():
    p = np.array([0.1, 0.2, 0.3, 0.4])
    g = np.array([1.0, -2.0, 0.5, 3.0])
    assert np.allclose(softmax_backward(g, p), g @ jacobian(p))


def test_the_same_gradient_for_all_outputs_moves_nothing():
    # The probabilities always add up to 1, so a loss that counts them all alike
    # cannot change.
    assert np.allclose(
        softmax_backward(np.array([[3.0, 3.0]]), np.array([[0.2, 0.8]])), [[0, 0]]
    )


def test_every_row_of_a_batch_is_on_its_own():
    rng = np.random.default_rng(0)
    p, g = softmax_forward(rng.normal(size=(2, 3, 5))), rng.normal(size=(2, 3, 5))
    got = softmax_backward(g, p)
    assert got.shape == (2, 3, 5)
    for i in np.ndindex(2, 3):
        assert np.allclose(got[i], g[i] @ jacobian(p[i]))


def test_the_gradient_is_the_measured_slope():
    rng = np.random.default_rng(1)
    x, g = rng.normal(size=(3, 5)), rng.normal(size=(3, 5))
    measured, h = np.empty_like(x), 1e-5
    for i in np.ndindex(x.shape):
        step = np.zeros_like(x)
        step[i] = h
        measured[i] = (
            (softmax_forward(x + step) - softmax_forward(x - step)) * g
        ).sum() / (2 * h)
    assert np.allclose(softmax_backward(g, softmax_forward(x)), measured, atol=1e-8)


def test_there_is_no_table_of_n_by_n():
    n = 1000  # the table would take 8 MB, the row takes 8 KB
    p, g = np.full((1, n), 1 / n), np.arange(float(n))[None]
    tracemalloc.start()
    softmax_backward(g, p)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert peak < 1_000_000, (
        f"the backward pass took {peak / 1e6:.1f} MB for a row of {n} numbers"
    )


def test_the_arrays_stay_as_they_were():
    x, p, g = np.array([[1.0, 2.0]]), np.array([[0.5, 0.5]]), np.array([[1.0, 0.0]])
    softmax_forward(x)
    softmax_backward(g, p)
    assert np.array_equal(x, [[1, 2]])
    assert np.array_equal(p, [[0.5, 0.5]])
    assert np.array_equal(g, [[1, 0]])
