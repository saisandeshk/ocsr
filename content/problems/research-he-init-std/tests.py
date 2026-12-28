import numpy as np
import pytest

from _load import load_solution

measured_init = load_solution(__file__).measured_init
relu = lambda z: np.maximum(z, 0)


def sums(X, weights, act):
    """What comes out of each layer before the activation."""
    out, h = [], X
    for W in weights:
        out.append(h @ W)
        h = act(out[-1])
    return out


def test_the_shapes_fit_together():
    weights, spread = measured_init(
        np.random.default_rng(0).normal(size=(50, 4)),
        [7, 3, 5],
        relu,
        np.random.default_rng(1),
    )
    assert [W.shape for W in weights] == [(4, 7), (7, 3), (3, 5)] and len(spread) == 3


def test_every_layer_has_the_wanted_size():
    X = np.random.default_rng(0).uniform(3, 90, size=(200, 30))
    for act in (relu, np.tanh, lambda z: z**2):
        for target in (1.0, 0.3):
            weights, _ = measured_init(
                X, [20, 40, 10], act, np.random.default_rng(2), target
            )
            assert np.allclose([z.std() for z in sums(X, weights, act)], target)


def test_the_sizes_after_the_activation_are_reported():
    X = np.random.default_rng(0).normal(size=(100, 10))
    weights, spread = measured_init(X, [16, 16], relu, np.random.default_rng(3))
    assert np.allclose(spread, [relu(z).std() for z in sums(X, weights, relu)])
    assert all(type(s) is float for s in spread)


def test_only_the_length_of_the_weights_is_changed():
    X = np.random.default_rng(0).normal(size=(60, 8))
    weights, _ = measured_init(X, [5, 9], np.tanh, np.random.default_rng(4))
    rng = np.random.default_rng(4)
    for W in weights:
        ratio = W / rng.normal(size=W.shape)
        assert np.allclose(ratio, ratio[0, 0]) and ratio[0, 0] > 0


def test_a_deep_network_keeps_its_signal():
    X = np.random.default_rng(0).normal(size=(300, 50)) * 1000
    _, spread = measured_init(X, [50] * 60, relu, np.random.default_rng(5))
    assert max(spread) / min(spread) < 2.5


def test_for_relu_it_finds_the_known_factor():
    X = np.random.default_rng(0).normal(size=(2000, 400))
    weights, _ = measured_init(X, [400, 400, 400], relu, np.random.default_rng(6))
    # The first layer has no ReLU before it: 1 / sqrt(400).
    # The others need sqrt(2) times as much.
    assert np.allclose([W.std() * 20 for W in weights], [1, 2**0.5, 2**0.5], rtol=0.06)


def test_a_dead_layer_is_reported():
    with pytest.raises(ValueError):
        measured_init(np.zeros((5, 3)), [4], relu, np.random.default_rng(0))
    with pytest.raises(ValueError):
        measured_init(
            np.ones((9, 3)), [4, 4], lambda z: 0 * z, np.random.default_rng(0)
        )


def test_the_data_is_not_changed():
    X = np.random.default_rng(0).normal(size=(20, 3))
    before = X.copy()
    measured_init(X, [4], relu, np.random.default_rng(0))
    assert np.array_equal(X, before)
