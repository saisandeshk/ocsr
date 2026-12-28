import math

import numpy as np

from _load import load_solution

gradient_sizes = load_solution(__file__).gradient_sizes


def test_one_unit_in_each_layer():
    # h_1 = tanh(1), h_2 = tanh(2 tanh(1)).
    h1 = math.tanh(1)
    h2 = math.tanh(2 * h1)
    got = gradient_sizes([np.array([[0.5]]), np.array([[2.0]])], np.array([2.0]))
    g1 = 2 * (1 - h2**2)
    assert got.shape == (3,) and np.allclose(got, [g1 * (1 - h1**2) * 0.5, g1, 1])


def test_no_layer_at_all():
    assert np.allclose(gradient_sizes([], np.array([5.0, 1.0, 2.0, 0.0])), [2])


def output(weights, h):
    for W in weights:
        h = np.tanh(W @ h)
    return h.sum()


def test_agrees_with_differences():
    rng = np.random.default_rng(0)
    for widths in ((3, 5, 2, 4), (4, 4, 4), (6, 1, 3)):
        weights = [rng.normal(size=(b, a)) for a, b in zip(widths, widths[1:])]
        h = rng.normal(size=widths[0])
        got = gradient_sizes(weights, h)
        assert got.shape == (len(widths),)
        for l in range(len(widths)):
            e = 1e-6 * np.eye(len(h))
            g = [
                (output(weights[l:], h + d) - output(weights[l:], h - d)) / 2e-6
                for d in e
            ]
            assert np.isclose(got[l], np.linalg.norm(g), atol=1e-7), (widths, l)
            if l < len(weights):
                h = np.tanh(weights[l] @ h)


def test_small_weights_make_it_vanish():
    rng = np.random.default_rng(1)
    weights = [rng.normal(size=(200, 200)) * 0.5 / 200**0.5 for _ in range(20)]
    sizes = gradient_sizes(weights, rng.normal(size=200))
    # Half the length in each layer.
    assert 0.3 < sizes[0] / sizes[-1] * 2**20 < 3 and (np.diff(sizes) > 0).all()


def test_a_rotation_keeps_the_length_of_a_tiny_signal():
    Q = np.linalg.qr(np.random.default_rng(2).normal(size=(6, 6)))[0]
    assert np.allclose(gradient_sizes([Q] * 50, np.full(6, 1e-6)), 6**0.5)


def test_units_at_their_limit_let_nothing_pass():
    got = gradient_sizes(
        [np.array([[100.0, 0.0]]), np.array([[1.0], [1.0]])], np.array([1.0, 1.0])
    )
    assert got[0] == 0 and got[1] > 0.5


def test_nothing_is_changed():
    weights, x = [np.array([[1.0, 2.0], [3.0, 4.0]])], np.array([0.1, 0.2])
    gradient_sizes(weights, x)
    assert (
        len(weights) == 1
        and weights[0].tolist() == [[1, 2], [3, 4]]
        and x.tolist() == [0.1, 0.2]
    )
