import numpy as np

from _load import load_solution

mod = load_solution(__file__)
small_steps, one_large_step = mod.small_steps, mod.one_large_step


def some(N=24, D=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=D), rng.normal(size=(N, D)), rng.normal(size=N)


def test_one_batch_is_one_step():
    # At w = 0,
    # the gradient is the mean of 2 * x * (0 - y) = -(2 * 1 * 3 + 2 * 2 * 1) / 2 = -5.
    X, y = np.array([[1.0], [2.0]]), np.array([3.0, 1.0])
    assert np.allclose(small_steps(np.zeros(1), X, y, 1, 0.1), [0.5])


def test_each_step_begins_where_the_last_one_ended():
    # First 0 + 0.1 * 6 = 0.6, then the gradient 2 * 2 * (1.2 - 1) = 0.8.
    X, y = np.array([[1.0], [2.0]]), np.array([3.0, 1.0])
    assert np.allclose(small_steps(np.zeros(1), X, y, 2, 0.1), [0.6 - 0.08])


def test_the_large_step_looks_at_all_rows_from_one_place():
    X, y = np.array([[1.0], [2.0]]), np.array([3.0, 1.0])
    assert np.allclose(one_large_step(np.zeros(1), X, y, 2, 0.1), [1.0])


def test_the_batches_come_in_order():
    w, X, y = some()
    want = w.copy()
    for i in range(0, 24, 6):
        A, b = X[i : i + 6], y[i : i + 6]
        want = want - 0.05 * 2 / 6 * A.T @ (A @ want - b)
    assert np.allclose(small_steps(w, X, y, 4, 0.05), want)


def test_with_one_batch_both_are_the_same():
    w, X, y = some()
    assert np.allclose(small_steps(w, X, y, 1, 0.1), one_large_step(w, X, y, 1, 0.1))


def test_tiny_steps_arrive_at_the_same_place():
    w, X, y = some(N=400, seed=1)
    gaps = []
    for lr in (1e-3, 1e-4, 1e-5):
        a, b = small_steps(w, X, y, 8, lr), one_large_step(w, X, y, 8, lr)
        gaps.append(np.linalg.norm(a - b) / np.linalg.norm(a - w))
    assert gaps[0] < 0.02 and np.allclose(np.divide(gaps[:2], gaps[1:]), 10, rtol=0.05)


def test_a_large_batch_can_throw_the_weights_away():
    w, X, y = some(N=400, seed=2)
    best = np.linalg.lstsq(X, y, rcond=None)[0]
    a, b = small_steps(w, X, y, 40, 0.05), one_large_step(w, X, y, 40, 0.05)
    assert (
        np.linalg.norm(a - best) < np.linalg.norm(w - best) < np.linalg.norm(b - best)
    )


def test_nothing_that_was_passed_in_is_changed():
    w, X, y = some()
    before = [a.copy() for a in (w, X, y)]
    small_steps(w, X, y, 4, 0.1)
    one_large_step(w, X, y, 4, 0.1)
    assert all(np.array_equal(a, b) for a, b in zip((w, X, y), before))
