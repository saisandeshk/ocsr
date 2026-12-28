import numpy as np

from _load import load_solution

_module = load_solution(__file__)
selu, selu_weights = _module.selu, _module.selu_weights

LAMBDA = 1.0507009873554805
ALPHA = 1.6732632423543772


def test_positive_inputs_are_scaled():
    assert np.allclose(
        selu(np.array([0.0, 1.0, 10.0])), [0, LAMBDA, 10 * LAMBDA], rtol=1e-12
    )


def test_negative_inputs_bend_toward_the_floor():
    # exp(-log 2) - 1 is -1/2, and far to the left only the -1 remains.
    x = np.array([-np.log(2), -100.0])
    assert np.allclose(selu(x), [-LAMBDA * ALPHA / 2, -LAMBDA * ALPHA], rtol=1e-12)


def test_a_standard_normal_keeps_mean_zero_and_variance_one():
    # The mean values as integrals over the bell curve, on a fine grid.
    z = np.linspace(-12, 12, 240_001)
    weight = np.exp(-(z**2) / 2) / np.sqrt(2 * np.pi) * (z[1] - z[0])
    assert abs((selu(z) * weight).sum()) < 1e-8
    assert abs((selu(z) ** 2 * weight).sum() - 1) < 1e-8


def test_the_weights_have_the_shape_and_the_variance():
    w = selu_weights(np.random.default_rng(0), 400, 100)
    assert w.shape == (400, 100)
    assert abs(w.mean()) < 0.001
    assert (
        abs(w.std() - 0.05) < 0.001
    )  # sqrt(1 / 400); the 40,000 draws leave an error of about 0.0002


def test_the_weights_come_from_the_generator():
    draw = lambda seed: selu_weights(np.random.default_rng(seed), 3, 4)
    assert np.array_equal(draw(1), draw(1))
    assert not np.array_equal(draw(1), draw(2))


def test_thirty_layers_keep_the_size_of_the_numbers():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(100, 300))
    for fan_out in [200, 300] * 15:
        x = selu(x @ selu_weights(rng, x.shape[1], fan_out))
        assert abs(x.mean()) < 0.15
        assert 0.7 < x.var() < 1.3


def test_numbers_of_the_wrong_size_find_their_way_back():
    rng = np.random.default_rng(2)
    for size in (0.2, 5.0):
        x = rng.normal(scale=size, size=(100, 300))
        for _ in range(30):
            x = selu(x @ selu_weights(rng, 300, 300))
        assert 0.7 < x.var() < 1.3


def test_large_inputs_do_not_overflow():
    with np.errstate(over="raise", invalid="raise"):
        got = selu(np.array([[1000.0, -1000.0], [0.0, 1e6]]))
    assert np.allclose(got, [[1000 * LAMBDA, -LAMBDA * ALPHA], [0, 1e6 * LAMBDA]])


def test_the_array_stays_as_it_was():
    x = np.array([-1.0, 1.0])
    selu(x)
    assert np.array_equal(x, [-1, 1])
