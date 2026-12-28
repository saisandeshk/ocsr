import numpy as np

from _load import load_solution

gd_step = load_solution(__file__).gd_step


def test_a_step_goes_against_the_gradient():
    w, b = gd_step(
        np.array([1.0, 2.0]),
        np.array([0.5]),
        np.array([0.1, -0.2]),
        np.array([0.05]),
        lr=10.0,
    )
    assert np.allclose(w, [0.0, 4.0]) and np.allclose(b, [0.0])


def test_weights_can_be_a_matrix():
    w, _ = gd_step(
        np.array([[1.0, 2.0], [3.0, 4.0]]),
        None,
        np.array([[1.0, 0.0], [0.0, -1.0]]),
        None,
        lr=0.5,
    )
    assert np.allclose(w, [[0.5, 2.0], [3.0, 4.5]])


def test_a_model_without_a_bias():
    w, b = gd_step(np.array([1.0]), None, np.array([1.0]), None, lr=0.5)
    assert b is None and np.allclose(w, [0.5])


def test_at_a_gradient_of_0_it_stays():
    w, b = gd_step(
        np.array([3.0, -1.0]), np.array([2.0]), np.zeros(2), np.zeros(1), lr=0.5
    )
    assert np.allclose(w, [3.0, -1.0]) and np.allclose(b, [2.0])


def test_each_step_multiplies_the_distance_by_the_same_factor():
    # The loss 3 w^2 has the curvature 6, so the factor is 1 - 6 * lr.
    for lr in (0.05, 0.3, 0.4):
        w = np.array([2.0])
        for _ in range(7):
            w, _ = gd_step(w, None, 6 * w, None, lr)
        assert np.isclose(w[0], 2 * (1 - 6 * lr) ** 7)


def test_many_steps_find_a_line():
    X, Y = np.array([[0.0], [1.0], [2.0]]), np.array([[1.0], [3.0], [5.0]])
    W, b = np.zeros((1, 1)), np.zeros(1)
    for _ in range(600):
        error = 2 / 3 * (X @ W.T + b - Y)
        W, b = gd_step(W, b, error.T @ X, error.sum(axis=0), lr=0.2)
    assert np.allclose(W, 2.0, atol=1e-6) and np.allclose(b, 1.0, atol=1e-6)


def test_the_old_weights_are_left_as_they_were():
    w, b, gw, gb = np.array([1.0]), np.array([2.0]), np.array([3.0]), np.array([4.0])
    gd_step(w, b, gw, gb, lr=1.0)
    assert [w[0], b[0], gw[0], gb[0]] == [1.0, 2.0, 3.0, 4.0]
