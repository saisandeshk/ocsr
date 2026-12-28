import math

import numpy as np

from _load import load_solution

bidirectional_rnn = load_solution(__file__).bidirectional_rnn


def weights(D, H, seed):
    rng = np.random.default_rng(seed)
    return tuple(rng.normal(size=shape) for shape in ((H, D), (H, H), (H,), (H,)))


def alone(xs, W, turned):
    """One sentence (T, D) with plain loops."""
    W_ih, W_hh, b_ih, b_hh = W
    h, out = np.zeros(len(W_hh)), [None] * len(xs)
    for t in reversed(range(len(xs))) if turned else range(len(xs)):
        z = W_ih @ xs[t] + b_ih + W_hh @ h + b_hh
        h = np.array([math.tanh(v) for v in z])
        out[t] = h
    return np.array(out)


def test_a_single_word_is_seen_by_both_sides():
    one = (np.array([[1.0]]), np.array([[0.5]]), np.zeros(1), np.zeros(1))
    two = (np.array([[-2.0]]), np.array([[0.5]]), np.zeros(1), np.zeros(1))
    got = bidirectional_rnn(np.array([[[0.3]]]), np.array([1]), one, two)
    assert np.allclose(got, [[[math.tanh(0.3), math.tanh(-0.6)]]])


def test_a_sentence_agrees_with_plain_loops():
    xs, fwd, bwd = (
        np.random.default_rng(0).normal(size=(5, 1, 3)),
        weights(3, 4, 1),
        weights(3, 4, 2),
    )
    got = bidirectional_rnn(xs, np.array([5]), fwd, bwd)
    assert got.shape == (5, 1, 8)
    assert np.allclose(got[:, 0, :4], alone(xs[:, 0], fwd, False))
    assert np.allclose(got[:, 0, 4:], alone(xs[:, 0], bwd, True))


def test_each_half_knows_one_side_only():
    xs, fwd, bwd = (
        np.random.default_rng(1).normal(size=(6, 1, 2)),
        weights(2, 3, 3),
        weights(2, 3, 4),
    )
    changed = xs.copy()
    changed[3] += 1
    moved = np.abs(
        bidirectional_rnn(changed, np.array([6]), fwd, bwd)
        - bidirectional_rnn(xs, np.array([6]), fwd, bwd)
    )
    left, right = moved[:, 0, :3].max(axis=1) > 0, moved[:, 0, 3:].max(axis=1) > 0
    assert left.tolist() == [False, False, False, True, True, True]
    assert right.tolist() == [True, True, True, True, False, False]


def test_the_filler_changes_nothing():
    rng = np.random.default_rng(2)
    xs, fwd, bwd, lengths = (
        rng.normal(size=(7, 4, 3)),
        weights(3, 5, 5),
        weights(3, 5, 6),
        np.array([7, 1, 4, 6]),
    )
    got = bidirectional_rnn(xs, lengths, fwd, bwd)
    for n, length in enumerate(lengths):
        own = bidirectional_rnn(xs[:length, n : n + 1], np.array([length]), fwd, bwd)
        assert np.allclose(got[:length, n], own[:, 0]), (
            "a sentence alone and the same one in a batch"
        )


def test_behind_the_end_all_is_zero():
    xs = np.random.default_rng(3).normal(size=(5, 3, 2))
    got = bidirectional_rnn(xs, np.array([2, 5, 3]), weights(2, 3, 7), weights(2, 3, 8))
    assert (
        not got[2:, 0].any()
        and got[:, 1].all()
        and not got[3:, 2].any()
        and got[2, 2].all()
    )


def test_garbage_in_the_filler_is_not_read():
    xs = np.random.default_rng(4).normal(size=(5, 2, 2))
    dirty = xs.copy()
    dirty[2:, 0] = 1e6
    W = weights(2, 3, 9), weights(2, 3, 10)
    assert np.allclose(
        bidirectional_rnn(xs, np.array([2, 5]), *W),
        bidirectional_rnn(dirty, np.array([2, 5]), *W),
    )


def test_what_is_passed_in_stays():
    xs, lengths, W = np.ones((3, 2, 2)), np.array([3, 1]), weights(2, 3, 11)
    bidirectional_rnn(xs, lengths, W, W)
    assert (xs == 1).all() and lengths.tolist() == [3, 1]
