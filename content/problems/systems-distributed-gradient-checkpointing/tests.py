import math
import weakref

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
Layer, checkpointed = mod.Layer, mod.checkpointed_grads


def plain(layers, x, g):
    """The usual way: keep everything."""
    inputs = []
    for layer in layers:
        inputs.append(x)
        x = layer.forward(x)
    grads = []
    for layer, x in zip(reversed(layers), reversed(inputs)):
        g, W = layer.backward(x, g)
        grads.append(W)
    return grads[::-1]


def some(L, seed=0):
    rng = np.random.default_rng(seed)
    widths = rng.integers(3, 7, L + 1)
    layers = [Layer(rng.normal(0, 0.5, (a, b))) for a, b in zip(widths, widths[1:])]
    return layers, rng.normal(size=(4, widths[0])), rng.normal(size=(4, widths[-1]))


class Watched(Layer):
    """Counts the calls, and how many of its outputs are alive at once."""

    alive: set = set()
    most = calls = backs = 0

    def forward(self, x):
        cls = Watched
        out = super().forward(x)
        cls.alive.add(id(out))
        weakref.finalize(out, cls.alive.discard, id(out))
        cls.calls += 1
        cls.most = max(cls.most, len(cls.alive))
        return out

    def backward(self, x, g):
        Watched.backs += 1
        return super().backward(x, g)


def watch(L, every):
    layers, x, g = some(L)
    Watched.alive, Watched.most, Watched.calls, Watched.backs = set(), 0, 0, 0
    checkpointed([Watched(layer.W) for layer in layers], x, g, every)
    return Watched.most, Watched.calls, Watched.backs


def test_the_gradients_are_those_of_the_usual_way():
    layers, x, g = some(8)
    want = plain(layers, x, g)
    for every in (1, 2, 4, 8):
        got = checkpointed(layers, x, g, every)
        assert len(got) == 8 and all(np.array_equal(a, b) for a, b in zip(got, want)), (
            every
        )


def test_segments_that_do_not_come_out_even():
    layers, x, g = some(7)
    want = plain(layers, x, g)
    for every in (2, 3, 5, 6, 20):
        assert all(
            np.array_equal(a, b)
            for a, b in zip(checkpointed(layers, x, g, every), want)
        ), every


def test_a_single_layer():
    layers, x, g = some(1)
    (got,) = checkpointed(layers, x, g, 3)
    assert np.array_equal(got, layers[0].backward(x, g)[1])


def test_only_a_few_arrays_are_kept():
    for L, every in ((36, 6), (30, 5), (17, 4)):
        most, _, _ = watch(L, every)
        assert most <= math.ceil(L / every) + every + 2, (
            f"{most} arrays at once for {L} layers in steps of {every}"
        )


def test_every_layer_runs_at_most_twice():
    for L, every in ((20, 4), (9, 2), (5, 1)):
        _, calls, backs = watch(L, every)
        assert calls <= 2 * L and backs == L


def test_nothing_that_was_passed_in_is_changed():
    layers, x, g = some(5)
    before = [a.copy() for a in (x, g, *(layer.W for layer in layers))]
    checkpointed(layers, x, g, 2)
    assert (
        all(
            np.array_equal(a, b)
            for a, b in zip((x, g, *(layer.W for layer in layers)), before)
        )
        and len(layers) == 5
    )
