import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
highway_layer, highway_stack = _module.highway_layer, _module.highway_stack


def some_layers(count, D, seed=0, bias=-1.0):
    rng = np.random.default_rng(seed)
    return [
        (
            rng.normal(size=(D, D)),
            rng.normal(size=D),
            rng.normal(size=(D, D)),
            rng.normal(size=D) + bias,
        )
        for _ in range(count)
    ]


def by_hand(x, W_h, b_h, W_t, b_t):
    """One layer with plain loops: the outputs and the gates."""
    y, t = np.zeros(x.shape), np.zeros(x.shape)
    for n in range(x.shape[0]):
        for i in range(x.shape[1]):
            h = math.tanh(sum(W_h[i, j] * x[n, j] for j in range(x.shape[1])) + b_h[i])
            t[n, i] = 1 / (
                1
                + math.exp(
                    -sum(W_t[i, j] * x[n, j] for j in range(x.shape[1])) - b_t[i]
                )
            )
            y[n, i] = t[n, i] * h + (1 - t[n, i]) * x[n, i]
    return y, t


def test_a_closed_gate_lets_the_input_pass():
    x, zero = np.array([[3.0, -2.0]]), np.zeros((2, 2))
    assert np.allclose(
        highway_layer(x, np.eye(2), np.zeros(2), zero, np.full(2, -50.0)), x
    )


def test_an_open_gate_gives_only_the_new_value():
    x, zero = np.array([[3.0, -2.0]]), np.zeros((2, 2))
    got = highway_layer(x, np.eye(2), np.array([0.0, 1.0]), zero, np.full(2, 50.0))
    assert np.allclose(got, [[math.tanh(3), math.tanh(-1)]])


def test_each_number_has_a_gate_of_its_own():
    # Gates of 1/4 and 3/4, and a transform that is 0.
    x, zero = np.array([[8.0, 8.0], [4.0, -4.0]]), np.zeros((2, 2))
    got = highway_layer(
        x, zero, np.zeros(2), zero, np.array([-math.log(3), math.log(3)])
    )
    assert np.allclose(got, [[6, 2], [3, -1]])


def test_one_layer_agrees_with_plain_loops():
    (layer,) = some_layers(1, 4)
    x = np.random.default_rng(1).normal(size=(3, 4))
    assert np.allclose(highway_layer(x, *layer), by_hand(x, *layer)[0])


def test_a_stack_goes_through_the_layers_in_order():
    layers, x = some_layers(3, 5), np.random.default_rng(2).normal(size=(2, 5))
    want, share = x, np.ones(x.shape)
    for layer in layers:
        want, t = by_hand(want, *layer)
        share = share * (1 - t)
    y, got = highway_stack(x, layers)
    assert np.allclose(y, want) and np.allclose(got, share)


def test_the_share_is_what_the_input_adds_to_the_output():
    # With gates that do not depend on x and no weights in the transform,
    # only the direct way is left.
    zero, rng = np.zeros((3, 3)), np.random.default_rng(3)
    layers = [(zero, rng.normal(size=3), zero, rng.normal(size=3)) for _ in range(6)]
    x, step = rng.normal(size=(4, 3)), 0.5
    y, share = highway_stack(x, layers)
    assert np.allclose((highway_stack(x + step, layers)[0] - y) / step, share)


def test_no_layers_change_nothing():
    x = np.array([[1.0, 2.0, 3.0]])
    y, share = highway_stack(x, [])
    assert np.array_equal(y, x) and np.array_equal(share, np.ones((1, 3)))


def test_a_negative_bias_keeps_the_input_through_fifty_layers():
    # Without weights in the gates, the share is (1 - sigmoid(bias)) to the power of 50.
    x, zero = np.random.default_rng(4).normal(size=(100, 10)), np.zeros((10, 10))
    for bias in (0.0, -2.0, -4.0):
        layers = [
            (W_h, b_h, zero, np.full(10, bias))
            for W_h, b_h, _, _ in some_layers(50, 10)
        ]
        y, share = highway_stack(x, layers)
        assert np.allclose(share, (1 / (1 + math.exp(bias))) ** 50)
    assert np.corrcoef(x.ravel(), y.ravel())[0, 1] > 0.5


def test_what_is_passed_in_stays():
    layers, x = some_layers(2, 3), np.ones((2, 3))
    before = [[a.copy() for a in layer] for layer in layers]
    highway_stack(x, layers)
    assert np.array_equal(x, np.ones((2, 3)))
    assert all(
        np.array_equal(a, b)
        for old, new in zip(before, layers)
        for a, b in zip(old, new)
    )
