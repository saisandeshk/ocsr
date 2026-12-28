import math
import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
measured = _module.measured
infinite = _module.infinite


def test_three_angles_by_hand():
    X = np.array([[2.0, 0.0]])
    Y = np.array([[3.0, 0.0], [0.0, 3.0], [-3.0, 0.0]])
    assert np.allclose(infinite(X, Y), [[3, 6 / (2 * math.pi), 0]], atol=1e-7)


def test_an_angle_of_sixty_degrees():
    y = np.array([[0.5, math.sqrt(3) / 2]])
    want = (math.sqrt(3) / 2 + 2 * math.pi / 3 * 0.5) / (2 * math.pi)
    assert np.allclose(infinite(np.array([[1.0, 0.0]]), y), [[want]])


def test_equal_inputs_give_half_the_squared_length():
    X = np.random.default_rng(0).normal(size=(200, 3))
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        K = infinite(X, X)
    assert np.allclose(np.diag(K), 0.5, atol=1e-7) and np.allclose(K, K.T)


def test_an_input_of_zeros():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        K = infinite(
            np.array([[0.0, 0.0], [1.0, 0.0]]),
            np.array([[0.0, 0.0], [2.0, 0.0], [0.0, 1.0]]),
        )
    assert np.allclose(K, [[0, 0, 0], [0, 1, 1 / (2 * math.pi)]])


def test_measuring_agrees_with_a_loop():
    rng = np.random.default_rng(1)
    X, Y = rng.normal(size=(2, 4)), rng.normal(size=(3, 4))
    W, got = (
        np.random.default_rng(5).normal(size=(7, 4)),
        measured(X, Y, 7, np.random.default_rng(5)),
    )
    assert got.shape == (2, 3)
    for i in range(2):
        for j in range(3):
            assert np.isclose(
                got[i, j], sum(max(0, w @ X[i]) * max(0, w @ Y[j]) for w in W) / 7
            ), (i, j)


def test_many_units_come_close_to_the_formula():
    rng = np.random.default_rng(2)
    X, Y = rng.normal(size=(3, 5)), rng.normal(size=(4, 5))
    want = infinite(X, Y)
    few = np.abs(measured(X, Y, 50, rng) - want).mean()
    many = np.abs(measured(X, Y, 100_000, rng) - want).mean()
    assert many < 0.05 and many < few / 5


def test_nothing_is_changed():
    X = np.array([[3.0, 4.0]])
    infinite(X, X)
    measured(X, X, 3, np.random.default_rng(0))
    assert X.tolist() == [[3, 4]]
