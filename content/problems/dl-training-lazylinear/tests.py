import numpy as np

from _load import load_solution

_module = load_solution(__file__)
LazyLinear = _module.LazyLinear


def counting(rng):
    """Two functions for the first values, and a list of the calls they got."""
    calls = []

    def weight_init(in_features, out_features):
        calls.append((in_features, out_features))
        return rng.normal(size=(out_features, in_features))

    def bias_init(out_features):
        calls.append(out_features)
        return rng.normal(size=out_features)

    return weight_init, bias_init, calls


def test_before_the_first_input_there_is_nothing():
    weight_init, bias_init, calls = counting(np.random.default_rng(0))
    layer = LazyLinear(3, weight_init, bias_init)
    assert layer.weight is None
    assert layer.bias is None
    assert layer.parameters() == []
    assert calls == []


def test_the_first_input_decides_the_shape():
    layer = LazyLinear(3)
    got = layer.forward(np.ones((5, 7)))
    assert got.shape == (5, 3)
    assert layer.weight.shape == (3, 7)
    assert layer.bias.shape == (3,)


def test_without_functions_it_starts_with_zeros():
    layer = LazyLinear(2)
    assert np.array_equal(layer.forward(np.ones((4, 3))), np.zeros((4, 2)))


def test_one_function_can_be_given_without_the_other():
    layer = LazyLinear(
        2, bias_init=lambda out_features: np.arange(1.0, out_features + 1)
    )
    assert np.allclose(layer.forward(np.ones((1, 3))), [[1, 2]])
    layer = LazyLinear(
        2,
        weight_init=lambda in_features, out_features: np.ones(
            (out_features, in_features)
        ),
    )
    assert np.allclose(layer.forward(np.ones((1, 3))), [[3, 3]])


def test_the_functions_get_their_lengths_and_run_once():
    weight_init, bias_init, calls = counting(np.random.default_rng(1))
    layer = LazyLinear(2, weight_init, bias_init)
    for batch in (4, 1, 9):
        layer.forward(np.ones((batch, 5)))
    assert sorted(calls, key=str) == [(5, 2), 2]


def test_the_output_is_that_of_a_linear_layer():
    weight_init, bias_init, _ = counting(np.random.default_rng(2))
    layer = LazyLinear(4, weight_init, bias_init)
    x = np.random.default_rng(3).normal(size=(6, 3))
    got = layer.forward(x)
    assert np.allclose(got, x @ layer.weight.T + layer.bias)


def test_the_last_axis_holds_the_features():
    layer = LazyLinear(4)
    assert layer.forward(np.ones((2, 5, 3))).shape == (2, 5, 4)
    assert layer.weight.shape == (4, 3)


def test_the_parameters_are_the_arrays_that_forward_uses():
    # An optimizer changes them in place, and the next call has to see it.
    layer = LazyLinear(2)
    x = np.array([[1.0, 2.0, 3.0]])
    layer.forward(x)
    weight, bias = layer.parameters()
    assert weight.shape == (2, 3)
    weight += 1
    bias += 10
    assert np.allclose(layer.forward(x), [[16, 16]])
