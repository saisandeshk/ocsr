import numpy as np

from _load import load_solution

_module = load_solution(__file__)
linear_forward = _module.linear_forward

WEIGHT = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])  # two features in, three out
BIAS = np.array([0.0, 0.0, 10.0])


def test_one_item_by_hand():
    assert np.allclose(
        linear_forward(np.array([[1.0, 2.0]]), WEIGHT, BIAS), [[1, 2, 13]]
    )


def test_every_item_of_a_batch_gets_the_bias():
    x = np.array([[1.0, 2.0], [5.0, 5.0], [0.0, 0.0], [-1.0, 1.0]])
    assert np.allclose(
        linear_forward(x, WEIGHT, BIAS),
        [[1, 2, 13], [5, 5, 20], [0, 0, 10], [-1, 1, 10]],
    )


def test_a_square_weight_has_the_output_first():
    # The first output uses the first row: 1 * 1 + 2 * 0 = 1,
    # the second 3 * 1 + 4 * 0 = 3.
    weight = np.array([[1.0, 2.0], [3.0, 4.0]])
    assert np.allclose(
        linear_forward(np.array([[1.0, 0.0]]), weight, np.zeros(2)), [[1, 3]]
    )


def test_without_a_bias_nothing_is_added():
    assert np.allclose(
        linear_forward(np.array([[1.0, 2.0]]), WEIGHT, None), [[1, 2, 3]]
    )


def test_a_single_item_without_a_batch():
    got = linear_forward(np.array([1.0, 2.0]), WEIGHT, BIAS)
    assert got.shape == (3,)
    assert np.allclose(got, [1, 2, 13])


def test_every_token_goes_through_the_same_layer():
    rng = np.random.default_rng(0)
    x, weight, bias = (
        rng.normal(size=(2, 4, 5)),
        rng.normal(size=(3, 5)),
        rng.normal(size=3),
    )
    got = linear_forward(x, weight, bias)
    assert got.shape == (2, 4, 3)
    for i in range(2):
        for t in range(4):
            want = [
                sum(weight[j, k] * x[i, t, k] for k in range(5)) + bias[j]
                for j in range(3)
            ]
            assert np.allclose(got[i, t], want)


def test_the_arrays_stay_as_they_were():
    x, weight, bias = np.ones((2, 2)), WEIGHT.copy(), BIAS.copy()
    linear_forward(x, weight, bias)
    assert np.array_equal(x, np.ones((2, 2)))
    assert np.array_equal(weight, WEIGHT)
    assert np.array_equal(bias, BIAS)
