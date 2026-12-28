import numpy as np

from _load import load_solution

_module = load_solution(__file__)
shared_directions, few_shot = _module.shared_directions, _module.few_shot


def world(D, k, T, N=200, noise=0.0, seed=0):
    """The true directions, the inputs and the answers of T related tasks."""
    rng = np.random.default_rng(seed)
    U = np.linalg.qr(rng.normal(size=(D, k)))[0]
    X = rng.normal(size=(N, D))
    return U, X, X @ U @ rng.normal(size=(k, T)) + noise * rng.normal(size=(N, T))


def test_the_direction_of_a_single_task():
    X = np.random.default_rng(0).normal(size=(20, 3))
    U = shared_directions(X, X @ np.array([[0.0], [3.0], [-4.0]]), 1)
    assert U.shape == (3, 1) and np.allclose(U[:, 0] * np.sign(U[1, 0]), [0, 0.6, -0.8])


def test_the_shared_space_is_found_without_noise():
    true, X, Y = world(D=12, k=3, T=7)
    U = shared_directions(X, Y, 3)
    assert U.shape == (12, 3) and np.allclose(U.T @ U, np.eye(3))
    # Two sets of axes for the same space have the same projection.
    assert np.allclose(U @ U.T, true @ true.T)


def test_the_directions_that_explain_most_come_first():
    X = np.random.default_rng(1).normal(size=(50, 4))
    W = np.array([[0.1, 0.0, 0.0], [0.0, 5.0, 5.0], [0.0, 1.0, -1.0], [0.0, 0.0, 0.0]])
    U = np.abs(shared_directions(X, X @ W, 2))
    assert np.allclose(U, [[0, 0], [1, 0], [0, 1], [0, 0]], atol=1e-8)


def test_a_new_task_needs_as_many_examples_as_directions():
    U, _, _ = world(D=40, k=3, T=5)
    w = U @ np.array([1.0, -2.0, 0.5])
    x = np.random.default_rng(2).normal(size=(3, 40))
    assert np.allclose(few_shot(x, x @ w, U), w)
    assert np.linalg.norm(few_shot(x, x @ w) - w) > 0.8 * np.linalg.norm(w)


def test_without_help_the_shortest_solution_is_taken():
    x, y = np.array([[1.0, 1.0, 0.0]]), np.array([4.0])
    assert np.allclose(few_shot(x, y), [2, 2, 0])


def test_fewer_examples_than_directions_still_fit():
    U, _, _ = world(D=10, k=4, T=5, seed=3)
    x, y = np.random.default_rng(4).normal(size=(2, 10)), np.array([1.0, -1.0])
    w = few_shot(x, y, U)
    assert w.shape == (10,) and np.allclose(x @ w, y) and np.allclose(U @ U.T @ w, w)


def test_more_old_tasks_sharpen_the_directions():
    off = []
    for T in (3, 30, 300):
        true, X, Y = world(D=20, k=3, T=T, N=40, noise=0.3, seed=5)
        U = shared_directions(X, Y, 3)
        off.append(np.linalg.norm(U @ U.T - true @ true.T))
    assert off[0] > 2 * off[1] > 4 * off[2]


def test_a_task_outside_of_the_space_cannot_be_learned():
    U = np.eye(5)[:, :2]
    x = np.random.default_rng(6).normal(size=(1000, 5))
    assert np.allclose(few_shot(x, x[:, 4], U)[2:], 0)


def test_what_is_passed_in_stays():
    U, X, Y = world(D=5, k=2, T=3)
    before = U.copy(), X.copy(), Y.copy()
    shared_directions(X, Y, 2)
    few_shot(X[:4], Y[:4, 0], U)
    assert all(np.array_equal(a, b) for a, b in zip(before, (U, X, Y)))
