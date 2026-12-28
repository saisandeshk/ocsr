import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
wavenet_receptive_field, Stream = _module.wavenet_receptive_field, _module.Stream


def whole(x, weights, dilations):
    """The outputs for a whole signal, layer after layer."""
    for (a, b), d in zip(weights, dilations):
        x = np.tanh(a * x + b * np.concatenate([np.zeros(d), x])[: len(x)])
    return x


def test_the_reach_of_small_and_large_stacks():
    assert (
        wavenet_receptive_field([1]) == 2
        and wavenet_receptive_field([1, 2, 4, 8]) == 16
    )
    assert wavenet_receptive_field([2**i for i in range(10)] * 3) == 3070
    assert (
        wavenet_receptive_field([1, 1, 1], kernel=3) == 7
        and wavenet_receptive_field([5], kernel=1) == 1
    )
    assert wavenet_receptive_field([]) == 1


def test_one_layer_sees_the_present_and_one_old_value():
    stream = Stream(np.array([[1.0, 0.5]]), [2])
    got = [stream.push(x) for x in (0.1, 0.2, 0.3, 0.4)]
    assert np.allclose(got, np.tanh([0.1, 0.2, 0.3 + 0.05, 0.4 + 0.1]))
    assert all(type(y) is float for y in got)


def test_the_stream_agrees_with_the_whole_signal():
    rng = np.random.default_rng(0)
    for dilations in ([1], [3, 1], [1, 2, 4, 8, 1, 2, 4, 8], [7, 7, 2]):
        weights, x = rng.normal(size=(len(dilations), 2)), rng.normal(size=60)
        stream = Stream(weights, dilations)
        assert np.allclose([stream.push(v) for v in x], whole(x, weights, dilations))


def test_an_impulse_is_heard_as_long_as_the_field_says():
    for dilations in ([1, 2, 4], [1, 2, 4, 1, 2, 4], [1, 1, 1]):
        stream = Stream(np.full((len(dilations), 2), 0.9), dilations)
        heard = [stream.push(x) != 0 for x in [1.0] + 40 * [0.0]]
        assert sum(heard) == wavenet_receptive_field(dilations) and heard == sorted(
            heard, reverse=True
        )


def test_two_streams_do_not_share_their_past():
    weights = np.ones((2, 2))
    one, other = Stream(weights, [1, 2]), Stream(weights, [1, 2])
    for _ in range(5):
        one.push(3.0)
    assert other.push(0.5) == math.tanh(math.tanh(0.5))


def test_no_layers_pass_the_sound_on():
    assert Stream(np.zeros((0, 2)), []).push(0.7) == 0.7


def test_a_long_dilation_costs_nothing_extra():
    stream = Stream(np.array([[0.1, 0.8]] * 3), [100_000, 100_000, 100_000])
    for _ in range(100_000):
        stream.push(0.0)
    assert stream.push(1.0) > 0


def test_the_weights_stay_as_they_are():
    weights = np.full((2, 2), 0.5)
    stream = Stream(weights, [1, 2])
    stream.push(1.0)
    assert (weights == 0.5).all()
