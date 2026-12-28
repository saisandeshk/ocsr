from itertools import combinations

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
example_gradients = _module.example_gradients
batch_error = _module.batch_error


def some(N, D, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, D)), rng.normal(size=N), rng.normal(size=D)


def over_all_batches(G, size):
    """The root of the mean squared distance, over every batch that can be drawn."""
    off = [
        np.sum((G[list(rows)].mean(axis=0) - G.mean(axis=0)) ** 2)
        for rows in combinations(range(len(G)), size)
    ]
    return np.sqrt(np.mean(off))


def test_two_examples_by_hand():
    X, y = np.array([[1.0, 2.0], [0.0, 3.0]]), np.array([1.0, 1.0])
    # The errors are 1 * 1 + 2 * 1 - 1 = 2 and 3 - 1 = 2.
    assert np.allclose(example_gradients(X, y, np.array([1.0, 1.0])), [[4, 8], [0, 12]])


def test_the_mean_is_the_gradient_of_the_mean_error():
    X, y, w = some(8, 3)
    f = lambda w: np.mean((X @ w - y) ** 2)
    want = [(f(w + h) - f(w - h)) / 2e-5 for h in 1e-5 * np.eye(3)]
    G = example_gradients(X, y, w)
    assert G.shape == (8, 3) and np.allclose(G.mean(axis=0), want)


def test_agrees_with_every_batch_that_can_be_drawn():
    X, y, w = some(7, 2, seed=1)
    G = np.array([2 * (x @ w - t) * x for x, t in zip(X, y)])
    for size in range(1, 8):
        got = batch_error(X, y, w, size)
        assert np.isclose(got, over_all_batches(G, size), atol=1e-7) and isinstance(
            got, float
        ), size


def test_as_many_examples_as_features():
    X, y, w = some(4, 4, seed=2)
    G = np.array([2 * (x @ w - t) * x for x, t in zip(X, y)])
    assert np.isclose(batch_error(X, y, w, 2), over_all_batches(G, 2))


def test_the_whole_table_has_no_error():
    X, y, w = some(20, 3, seed=3)
    assert batch_error(X, y, w, 20) == 0


def test_four_times_the_batch_halves_the_error():
    X, y, w = some(20_000, 3, seed=4)
    assert np.isclose(batch_error(X, y, w, 8) / batch_error(X, y, w, 32), 2, rtol=1e-3)


def test_examples_that_all_agree_have_no_error():
    X, y = np.ones((5, 2)), np.full(5, 3.0)
    assert np.isclose(batch_error(X, y, np.array([1.0, 1.0]), 1), 0)


def test_the_data_stay_as_they_were():
    X, y, w = np.array([[1.0], [2.0]]), np.array([1.0, 0.0]), np.array([1.0])
    batch_error(X, y, w, 1)
    assert X.tolist() == [[1], [2]] and y.tolist() == [1, 0] and w.tolist() == [1]
