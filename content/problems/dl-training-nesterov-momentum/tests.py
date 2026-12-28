import numpy as np

from _load import load_solution

_module = load_solution(__file__)
look_ahead = _module.look_ahead
nesterov_step = _module.nesterov_step


def test_two_steps_by_hand():
    # g = 2, v = 2, w = 1 - 0.1 * (2 + 0.5 * 2)
    w, v = nesterov_step(np.array([1.0]), np.array([2.0]), np.array([0.0]), 0.1, 0.5)
    assert np.allclose(w, [0.7]) and np.allclose(v, [2])
    # g = 1, v = 0.5 * 2 + 1, w = 0.7 - 0.1 * (1 + 0.5 * 2)
    w, v = nesterov_step(w, np.array([1.0]), v, 0.1, 0.5)
    assert np.allclose(w, [0.5]) and np.allclose(v, [2])


def test_looking_ahead_by_hand():
    # For f = w^2 / 2 the gradient is w.
    # v = 1 and w = 0.9, so the next look is at 0.9 - 0.05.
    got = look_ahead(lambda w: w, np.array([1.0]), 0.1, 0.5, 2)
    assert got.shape == (2, 1) and np.allclose(got, [[1], [0.85]])


def test_both_forms_go_through_the_same_points():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(4, 4))
    grad = lambda w: A.T @ (A @ w) + np.sin(w)
    for lr, momentum in ((0.01, 0.9), (0.05, 0.5), (0.02, 0.99)):
        w, v = np.ones(4), np.zeros(4)
        for point in look_ahead(grad, np.ones(4), lr, momentum, 25):
            assert np.allclose(w, point), (lr, momentum)
            w, v = nesterov_step(w, grad(w), v, lr, momentum)


def test_without_momentum_it_is_plain_descent():
    got = look_ahead(lambda w: 2 * w, np.array([1.0, -4.0]), 0.25, 0, 3)
    assert np.allclose(got, [[1, -4], [0.5, -2], [0.25, -1]])
    w, v = nesterov_step(np.array([1.0]), np.array([3.0]), np.array([7.0]), 0.1, 0)
    assert np.allclose(w, [0.7]) and np.allclose(v, [3])


def test_steep_directions_calm_down_faster_than_with_plain_momentum():
    lr, momentum, w, v = 0.05, 0.9, np.array([1.0]), np.zeros(1)
    path = look_ahead(lambda w: 15 * w, np.array([1.0]), lr, momentum, 40)
    for _ in range(40):
        v = momentum * v + 15 * w
        w = w - lr * v
    # The factors per step are sqrt(0.9 * 0.25) and sqrt(0.9).
    assert abs(path[-1, 0]) < 1e-10 and abs(w[0]) > 1e-3


def test_one_gradient_for_each_step():
    calls = []
    look_ahead(lambda w: calls.append(1) or w, np.ones(2), 0.1, 0.9, 7)
    assert len(calls) == 7


def test_any_shape_and_nothing_is_changed():
    w, g, v = np.ones((2, 3)), np.full((2, 3), 2.0), np.full((2, 3), 3.0)
    new_w, new_v = nesterov_step(w, g, v, 0.1, 0.9)
    assert new_w.shape == (2, 3) and new_v.shape == (2, 3)
    start = np.array([1.0])
    look_ahead(lambda w: w, start, 0.1, 0.9, 3)
    assert (
        (w == 1).all() and (g == 2).all() and (v == 3).all() and start.tolist() == [1]
    )
