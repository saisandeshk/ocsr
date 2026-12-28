import numpy as np

from _load import load_solution

_module = load_solution(__file__)
rnn_cell_backward, rnn_backward = _module.rnn_cell_backward, _module.rnn_backward
rnn_cell_forward = load_solution("seq-rnn-cell-forward").rnn_cell_forward


def weights(D, H, seed=0):
    rng = np.random.default_rng(seed)
    return [0.7 * rng.normal(size=shape) for shape in ((H, D), (H, H), (H,), (H,))]


def run(xs, h0, W):
    hs = [h0]
    for x in xs:
        hs.append(rnn_cell_forward(x, hs[-1], *W))
    return np.array(hs)


def slopes(f, a, eps=1e-6):
    """The gradient of f() with respect to the array a,
    by small changes of its numbers."""
    out = np.zeros(a.shape)
    for index in np.ndindex(a.shape):
        old = a[index]
        a[index] = old + eps
        up = f()
        a[index] = old - eps
        out[index] = (up - f()) / (2 * eps)
        a[index] = old
    return out


def test_one_step_by_hand():
    # h' = 0.6, slope 1 - 0.36 = 0.64, G_z = 5 * 0.64 = 3.2.
    got = rnn_cell_backward(
        *(np.array([[v]]) for v in (5.0, 0.6, 2.0, -1.0, 3.0, 10.0))
    )
    assert np.allclose([g.item() for g in got], [9.6, 32, 6.4, -3.2, 3.2, 3.2])


def test_one_step_agrees_with_small_changes():
    rng = np.random.default_rng(1)
    x, h, W = rng.normal(size=(3, 2)), rng.normal(size=(3, 4)), weights(2, 4)
    c = rng.normal(size=(3, 4))
    loss = lambda: (rnn_cell_forward(x, h, *W) * c).sum()
    got = rnn_cell_backward(c, rnn_cell_forward(x, h, *W), x, h, W[0], W[1])
    for g, a in zip(got, (x, h, *W)):
        assert g.shape == a.shape and np.allclose(g, slopes(loss, a), atol=1e-6)


def test_a_saturated_memory_passes_nothing_on():
    got = rnn_cell_backward(
        np.ones((1, 2)),
        np.array([[1.0, -1.0]]),
        np.ones((1, 3)),
        np.ones((1, 2)),
        np.ones((2, 3)),
        np.eye(2),
    )
    assert not any(g.any() for g in got)


def test_a_sequence_of_one_step_is_one_cell():
    rng = np.random.default_rng(2)
    xs, W = rng.normal(size=(1, 3, 2)), weights(2, 4)
    hs, grads = run(xs, rng.normal(size=(3, 4)), W), rng.normal(size=(1, 3, 4))
    want = rnn_cell_backward(grads[0], hs[1], xs[0], hs[0], W[0], W[1])
    for g, w in zip(
        rnn_backward(xs, hs, grads, W[0], W[1]), (want[2], want[3], want[4])
    ):
        assert np.allclose(g, w)


def test_the_error_of_the_last_step_reaches_the_first():
    # Only the last output counts, and only the first input is not 0.
    xs = np.zeros((4, 1, 1))
    xs[0] = 0.5
    W = [np.array([[1.0]]), np.array([[0.8]]), np.zeros(1), np.zeros(1)]
    hs, grads = run(xs, np.zeros((1, 1)), W), np.zeros((4, 1, 1))
    grads[-1] = 1.0
    way = np.prod(1 - hs[1:] ** 2) * 0.8**3 * 0.5
    assert np.allclose(rnn_backward(xs, hs, grads, W[0], W[1])[0], way) and way > 0.05


def test_all_steps_agree_with_small_changes():
    rng = np.random.default_rng(3)
    xs, h0, W = (
        rng.normal(size=(6, 3, 2)),
        rng.normal(size=(3, 4)),
        weights(2, 4, seed=4),
    )
    c = rng.normal(size=(6, 3, 4))
    loss = lambda: (run(xs, h0, W)[1:] * c).sum()
    got = rnn_backward(xs, run(xs, h0, W), c, W[0], W[1])
    for g, a in zip(got, W[:3]):
        assert g.shape == a.shape and np.allclose(g, slopes(loss, a), atol=1e-5)


def test_what_is_passed_in_stays():
    rng = np.random.default_rng(5)
    xs, W = rng.normal(size=(3, 2, 2)), weights(2, 3)
    hs, grads = run(xs, np.zeros((2, 3)), W), rng.normal(size=(3, 2, 3))
    before = [a.copy() for a in (xs, hs, grads, W[0], W[1])]
    rnn_backward(xs, hs, grads, W[0], W[1])
    assert all(
        np.array_equal(a, b) for a, b in zip(before, (xs, hs, grads, W[0], W[1]))
    )
