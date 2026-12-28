import numpy as np

from _load import load_solution

_module = load_solution(__file__)
halve, listen = _module.halve, _module.listen
bidirectional_rnn = load_solution("seq-rnn-bidirectional").bidirectional_rnn


def layers_for(D, H, count, seed=0):
    rng = np.random.default_rng(seed)
    draw = lambda d: tuple(
        0.5 * rng.normal(size=s) for s in ((H, d), (H, H), (H,), (H,))
    )
    return [(draw(d), draw(d)) for d in [D] + [4 * H] * (count - 1)]


def test_neighbors_in_time_stand_side_by_side():
    xs = np.arange(4 * 3 * 2.0).reshape(4, 3, 2)
    got, lengths = halve(xs, np.array([4, 4, 4]))
    assert got.shape == (2, 3, 4) and lengths.tolist() == [2, 2, 2]
    for t in range(2):
        for n in range(3):
            assert got[t, n].tolist() == [*xs[2 * t, n], *xs[2 * t + 1, n]]


def test_an_odd_end_is_filled_with_zeros():
    got, lengths = halve(np.ones((5, 1, 2)), np.array([5]))
    assert (
        got.shape == (3, 1, 4)
        and got[2, 0].tolist() == [1, 1, 0, 0]
        and lengths.tolist() == [3]
    )
    got, lengths = halve(np.ones((1, 1, 1)), np.array([1]))
    assert got.tolist() == [[[1, 0]]] and lengths.tolist() == [1]


def test_what_lies_behind_the_end_is_not_taken_along():
    xs = np.full((6, 3, 1), 7.0)
    got, lengths = halve(xs, np.array([6, 3, 2]))
    assert lengths.tolist() == [3, 2, 1]
    assert got[:, 1].tolist() == [[7, 7], [7, 0], [0, 0]] and got[:, 2].tolist() == [
        [7, 7],
        [0, 0],
        [0, 0],
    ]


def test_one_layer_reads_all_steps():
    xs, lengths, layers = (
        np.random.default_rng(1).normal(size=(7, 2, 3)),
        np.array([7, 4]),
        layers_for(3, 5, 1),
    )
    out, new = listen(xs, lengths, layers)
    assert np.allclose(
        out, bidirectional_rnn(xs, lengths, *layers[0])
    ) and new.tolist() == [7, 4]


def test_the_steps_are_halved_before_each_further_layer():
    xs, lengths, layers = (
        np.random.default_rng(2).normal(size=(9, 2, 3)),
        np.array([9, 6]),
        layers_for(3, 2, 3),
    )
    out, new = listen(xs, lengths, layers)
    want, n = bidirectional_rnn(xs, lengths, *layers[0]), lengths
    for layer in layers[1:]:
        want, n = halve(want, n)
        want = bidirectional_rnn(want, n, *layer)
    assert out.shape == (3, 2, 4) and np.allclose(out, want) and new.tolist() == [3, 2]


def test_a_recording_alone_gives_the_same_as_in_a_batch():
    rng = np.random.default_rng(3)
    xs, layers = rng.normal(size=(12, 3, 2)), layers_for(2, 3, 3, seed=4)
    lengths = np.array([12, 5, 1])
    out, new = listen(xs, lengths, layers)
    for i, length in enumerate(lengths):
        own, own_length = listen(xs[:length, i : i + 1], np.array([length]), layers)
        assert new[i] == own_length[0] and np.allclose(out[: new[i], i], own[:, 0])


def test_the_lengths_are_rounded_up_in_every_layer():
    layers = layers_for(1, 1, 4)
    for T in (1, 2, 7, 8, 9, 100, 1000):
        out, new = listen(np.ones((T, 1, 1)), np.array([T]), layers)
        assert len(out) == new[0] == -(-T // 8)


def test_what_is_passed_in_stays():
    xs, lengths = np.ones((4, 2, 1)), np.array([4, 1])
    halve(xs, lengths)
    listen(xs, lengths, layers_for(1, 2, 2))
    assert (xs == 1).all() and lengths.tolist() == [4, 1]
