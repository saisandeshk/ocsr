import numpy as np

from _load import load_solution

_module = load_solution(__file__)
layer = _module.layer
network = _module.network


def some_layers(sizes, seed=0):
    rng = np.random.default_rng(seed)
    return [
        (rng.normal(size=(M, N)), rng.normal(size=M)) for N, M in zip(sizes, sizes[1:])
    ]


def by_differences(f, x, eps=1e-6):
    return np.stack(
        [(f(x + h) - f(x - h)) / (2 * eps) for h in eps * np.eye(len(x))], axis=1
    )


def test_one_input_and_one_output():
    # tanh(0.5) = 0.462117, and the slope is 2 * (1 - 0.462117^2).
    y, J = layer(np.array([[2.0]]), np.array([0.5]), np.array([0.0]))
    assert np.allclose(y, [0.462117], atol=1e-6) and np.allclose(
        J, [[1.572895]], atol=1e-6
    )


def test_where_tanh_is_steepest_the_jacobian_is_the_matrix():
    W = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    y, J = layer(W, np.zeros(2), np.zeros(3))
    assert np.allclose(y, 0) and np.allclose(J, W)


def test_a_row_for_each_output_and_a_column_for_each_input():
    [(W, b)] = some_layers([4, 2])
    x = np.array([0.5, -1.0, 0.2, 2.0])
    y, J = layer(W, b, x)
    assert y.shape == (2,) and J.shape == (2, 4)
    assert np.allclose(J, by_differences(lambda z: np.tanh(W @ z + b), x))


def test_a_square_layer_scales_the_rows():
    [(W, b)] = some_layers([3, 3], seed=4)
    x = np.array([1.0, -0.5, 0.3])
    assert np.allclose(
        layer(W, b, x)[1], by_differences(lambda z: np.tanh(W @ z + b), x)
    )


def test_several_layers_agree_with_differences():
    for sizes in ([3, 5, 2], [4, 4, 4], [2, 6, 3, 1]):
        layers = some_layers(sizes, seed=len(sizes))

        def run(x):
            for W, b in layers:
                x = np.tanh(W @ x + b)
            return x

        x = np.random.default_rng(1).normal(size=sizes[0])
        y, J = network(layers, x)
        assert np.allclose(y, run(x)) and J.shape == (sizes[-1], sizes[0]), sizes
        assert np.allclose(J, by_differences(run, x), atol=1e-7), sizes


def test_no_layer_at_all():
    y, J = network([], np.array([1.0, 2.0]))
    assert np.allclose(y, [1, 2]) and np.allclose(J, np.eye(2))


def test_whole_numbers_and_unchanged_inputs():
    W, b, x = np.array([[1, 0], [1, 1]]), np.array([0, 1]), np.array([0, 1])
    y, J = network([(W, b), (W, b)], x)
    assert J.shape == (2, 2) and x.tolist() == [0, 1]
    assert W.tolist() == [[1, 0], [1, 1]] and b.tolist() == [0, 1]
    assert np.allclose(y, np.tanh(W @ np.tanh(W @ x + b) + b))
