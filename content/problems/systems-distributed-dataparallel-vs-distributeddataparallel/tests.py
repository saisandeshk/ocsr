import numpy as np

from _load import load_solution

_module = load_solution(__file__)
local_gradient = _module.local_gradient
parallel_step = _module.parallel_step


def some(n, D=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=D), rng.normal(size=(n, D)), rng.normal(size=n)


def cut(X, y, *cuts):
    return list(zip(np.split(X, cuts), np.split(y, cuts)))


def whole(w, X, y, lr):
    """One step of a single GPU, with the gradient from differences of the loss."""
    loss = lambda v: np.mean((X @ v - y) ** 2)  # noqa: E731
    e = 1e-6 * np.eye(len(w))
    return w - lr * np.array([(loss(w + d) - loss(w - d)) / 2e-6 for d in e])


def test_the_gradient_of_one_gpu_by_hand():
    # Errors 1 and 3: 2 / 2 * (1 * 1 + 2 * 3).
    got = local_gradient(
        np.array([2.0]), np.array([[1.0], [2.0]]), np.array([1.0, 1.0])
    )
    assert np.allclose(got, [7.0])


def test_equal_parts_give_the_step_of_a_single_gpu():
    w, X, y = some(12)
    for new in parallel_step([w] * 3, cut(X, y, 4, 8), lr=0.1):
        assert np.allclose(new, whole(w, X, y, 0.1), atol=1e-6)


def test_parts_of_different_sizes_give_the_same_step_too():
    w, X, y = some(11, seed=1)
    for cuts in ((1,), (10,), (2, 3, 9)):
        got = parallel_step([w] * (len(cuts) + 1), cut(X, y, *cuts), lr=0.2)
        assert all(np.allclose(new, whole(w, X, y, 0.2), atol=1e-6) for new in got)


def test_a_gpu_without_examples_still_takes_the_step():
    w, X, y = some(6, seed=2)
    assert np.array_equal(local_gradient(w, X[:0], y[:0]), np.zeros(3))
    got = parallel_step([w, w, w], cut(X, y, 6, 6), lr=0.1)
    assert len(got) == 3 and all(
        np.allclose(new, whole(w, X, y, 0.1), atol=1e-6) for new in got
    )


def test_the_copies_stay_equal_over_many_steps():
    w, X, y = some(20, seed=3)
    weights, alone = [w, w, w], w
    for _ in range(50):
        weights = parallel_step(weights, cut(X, y, 3, 11), lr=0.05)
        alone = alone - 0.05 * 2 / 20 * X.T @ (X @ alone - y)
    assert all(np.array_equal(v, weights[0]) for v in weights) and np.allclose(
        weights[0], alone
    )


def test_the_copies_do_not_share_their_memory():
    w, X, y = some(4, seed=4)
    a, b = parallel_step([w, w], cut(X, y, 2), lr=0.1)
    before = b.copy()
    a[:] = 0
    assert np.array_equal(b, before)


def test_nothing_that_was_passed_in_is_changed():
    w, X, y = some(5, seed=5)
    weights, before = [w.copy(), w.copy()], [w.copy(), X.copy(), y.copy()]
    parallel_step(weights, cut(X, y, 2), lr=0.1)
    assert all(np.array_equal(v, before[0]) for v in weights)
    assert np.array_equal(X, before[1]) and np.array_equal(y, before[2])
