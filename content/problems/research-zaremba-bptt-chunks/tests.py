import math

import numpy as np

from _load import load_solution

train_in_chunks = load_solution(__file__).train_in_chunks


def some(T=7, N=3, D=2, H=4, seed=0):
    rng = np.random.default_rng(seed)
    weights = tuple(
        0.5 * rng.normal(size=shape) for shape in ((H, D), (H, H), (H,), (H,))
    )
    return rng.normal(size=(T, N, D)), rng.normal(size=(T, N)), weights


def loss_of(xs, targets, weights, h):
    """The mean squared error of a piece, and the last memory."""
    W_ih, W_hh, b, c = weights
    total = 0.0
    for x, target in zip(xs, targets):
        h = np.tanh(x @ W_ih.T + h @ W_hh.T + b)
        total += ((h @ c - target) ** 2).mean()
    return total / len(xs), h


def step_of(xs, targets, weights, h, lr):
    """One step of descent on a piece, with slopes from small changes."""
    weights = [w.copy() for w in weights]
    grads = [np.zeros(w.shape) for w in weights]
    for w, g in zip(weights, grads):
        for index in np.ndindex(w.shape):
            old = w[index]
            w[index] = old + 1e-6
            up = loss_of(xs, targets, weights, h)[0]
            w[index] = old - 1e-6
            g[index] = (up - loss_of(xs, targets, weights, h)[0]) / 2e-6
            w[index] = old
    return [w - lr * g for w, g in zip(weights, grads)]


def test_a_rate_of_zero_only_measures():
    xs, targets, weights = some()
    new, losses = train_in_chunks(xs, targets, weights, 7, 0.0)
    assert losses.shape == (1,) and np.isclose(
        losses[0], loss_of(xs, targets, weights, np.zeros((3, 4)))[0]
    )
    assert all(np.array_equal(a, b) for a, b in zip(new, weights))


def test_the_last_piece_may_be_shorter():
    xs, targets, weights = some()
    for length in (1, 2, 3, 6, 7, 50):
        assert len(train_in_chunks(xs, targets, weights, length, 0.1)[1]) == math.ceil(
            7 / length
        )


def test_with_the_memory_the_pieces_are_one_sequence():
    xs, targets, weights = some(T=8)
    _, losses = train_in_chunks(xs, targets, weights, 2, 0.0)
    h = np.zeros((3, 4))
    for i in range(4):
        want, h = loss_of(xs[2 * i : 2 * i + 2], targets[2 * i : 2 * i + 2], weights, h)
        assert np.isclose(losses[i], want)


def test_without_the_memory_each_piece_starts_empty():
    xs, targets, weights = some(T=6)
    _, losses = train_in_chunks(xs, targets, weights, 3, 0.0, carry=False)
    want = [
        loss_of(xs[i : i + 3], targets[i : i + 3], weights, np.zeros((3, 4)))[0]
        for i in (0, 3)
    ]
    assert np.allclose(losses, want)


def test_every_piece_makes_a_step_that_ends_at_its_border():
    xs, targets, weights = some(T=5, seed=1)
    got, losses = train_in_chunks(xs, targets, weights, 2, 0.3)
    h, want, wanted = np.zeros((3, 4)), weights, []
    for s in (0, 2, 4):
        piece = xs[s : s + 2], targets[s : s + 2]
        loss, last = loss_of(*piece, want, h)
        want = step_of(*piece, want, h, 0.3)
        h = last
        wanted.append(loss)
    assert np.allclose(losses, wanted, atol=1e-6)
    assert all(np.allclose(a, b, atol=1e-6) for a, b in zip(got, want))


def test_a_long_distance_needs_a_longer_piece():
    rng = np.random.default_rng(0)
    start = (
        0.3 * rng.normal(size=(16, 1)),
        0.5 * np.linalg.qr(rng.normal(size=(16, 16)))[0],
        np.zeros(16),
        np.zeros(16),
    )
    xs = rng.choice([-1.0, 1.0], size=(6000, 32, 1))
    targets = np.concatenate([np.zeros((6, 32)), xs[:-6, :, 0]])
    left = [
        train_in_chunks(xs, targets, start, length, 0.1)[1][-10:].mean()
        for length in (3, 12)
    ]
    assert left[0] > 0.7 and left[1] < 0.1


def test_what_is_passed_in_stays():
    xs, targets, weights = some()
    before = [a.copy() for a in (xs, targets, *weights)]
    train_in_chunks(xs, targets, weights, 3, 0.5)
    assert all(np.array_equal(a, b) for a, b in zip(before, (xs, targets, *weights)))
