import numpy as np

from _load import load_solution

_module = load_solution(__file__)
drop, stacked_rnn = _module.drop, _module.stacked_rnn


class _Draws:
    """Hands out given arrays in place of random ones,
    and keeps the shapes that were asked for."""

    def __init__(self, *arrays):
        self.arrays, self.shapes = list(arrays), []

    def random(self, shape):
        self.shapes.append(tuple(shape))
        return (
            np.broadcast_to(self.arrays.pop(0), shape)
            if self.arrays
            else np.full(shape, 0.999)
        )


def weights(D, H, seed):
    rng = np.random.default_rng(seed)
    return tuple(0.6 * rng.normal(size=shape) for shape in ((H, D), (H, H), (H,), (H,)))


def plain(xs, layers):
    """The outputs without any noise: layer after layer instead of step after step."""
    for W_ih, W_hh, b_ih, b_hh in layers:
        h, out = np.zeros((xs.shape[1], len(W_hh))), []
        for x in xs:
            h = np.tanh(x @ W_ih.T + b_ih + h @ W_hh.T + b_hh)
            out.append(h)
        xs = np.array(out)
    return xs


def test_the_draw_decides_what_stays():
    got = drop(
        np.array([[1.0, 2.0, 3.0, 4.0]]),
        0.25,
        _Draws(np.array([[0.1, 0.25, 0.24, 0.9]])),
    )
    assert np.allclose(got, [[0, 2 / 0.75, 0, 4 / 0.75]])


def test_without_noise_it_is_a_plain_stack():
    xs, layers = (
        np.random.default_rng(0).normal(size=(5, 3, 2)),
        [weights(2, 4, 1), weights(4, 3, 2)],
    )
    got = stacked_rnn(xs, layers, 0.0, np.random.default_rng(0))
    assert got.shape == (5, 3, 3) and np.allclose(got, plain(xs, layers))


def test_the_draws_go_from_the_bottom_to_the_top():
    draws = _Draws()
    stacked_rnn(np.zeros((2, 6, 2)), [weights(2, 4, 1), weights(4, 3, 2)], 0.5, draws)
    assert draws.shapes == [(6, 2), (6, 4), (6, 3)] * 2


def test_the_memory_survives_when_its_way_up_is_dropped():
    # Step 0: the input stays, the output is dropped.
    # Step 1: no input, and the output stays.
    keep = np.eye(1), np.eye(1), np.zeros(1), np.zeros(1)
    got = stacked_rnn(
        np.array([[[0.3]], [[0.0]]]), [keep], 0.5, _Draws(0.9, 0.1, 0.9, 0.9)
    )
    assert got[0, 0, 0] == 0 and np.isclose(got[1, 0, 0], 2 * np.tanh(np.tanh(0.6)))


def test_a_dropped_input_never_comes_back():
    keep = np.eye(1), np.eye(1), np.zeros(1), np.zeros(1)
    assert not stacked_rnn(np.array([[[0.3]], [[0.0]]]), [keep], 0.5, _Draws(0.1)).any()


def test_two_layers_agree_with_masks_by_hand():
    rng = np.random.default_rng(3)
    xs, layers, T = rng.normal(size=(4, 2, 3)), [weights(3, 5, 4), weights(5, 2, 5)], 4
    got = stacked_rnn(xs, layers, 0.3, np.random.default_rng(6))
    r, masks = np.random.default_rng(6), []
    for _ in range(T):
        masks.append([(r.random((2, size)) >= 0.3) / 0.7 for size in (3, 5, 2)])
    first = plain(np.array([x * m[0] for x, m in zip(xs, masks)]), layers[:1])
    second = plain(np.array([h * m[1] for h, m in zip(first, masks)]), layers[1:])
    assert np.allclose(got, [h * m[2] for h, m in zip(second, masks)])


def test_the_chance_to_get_through_does_not_depend_on_the_distance():
    keep = np.eye(1), np.eye(1), np.zeros(1), np.zeros(1)
    xs = np.zeros((41, 20_000, 1))
    xs[0] = 0.001
    out = stacked_rnn(xs, [keep], 0.3, np.random.default_rng(7))
    assert all(abs(np.mean(out[t] != 0) - 0.7**2) < 0.02 for t in (0, 1, 10, 40))


def test_what_is_passed_in_stays():
    xs, layers = np.ones((3, 2, 2)), [weights(2, 2, 8)]
    before = [a.copy() for a in layers[0]]
    stacked_rnn(xs, layers, 0.5, np.random.default_rng(0))
    assert (xs == 1).all() and all(
        np.array_equal(a, b) for a, b in zip(before, layers[0])
    )
