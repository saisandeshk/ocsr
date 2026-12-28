import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
forward, backward, td_step = mod.forward, mod.backward, mod.td_step


def network(D, H, O, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=(D, H)),
        rng.normal(size=H),
        rng.normal(size=(H, O)),
        rng.normal(size=O),
    ]


def slopes(net, loss, h=1e-6):
    out = []
    for w in net:
        g = np.zeros_like(w)
        for i in np.ndindex(w.shape):
            old = w[i]
            w[i] = old + h
            up = loss()
            w[i] = old - h
            g[i] = (up - loss()) / (2 * h)
            w[i] = old
        out.append(g)
    return out


def test_forward_by_hand():
    net = [
        np.array([[1.0, -1.0], [2.0, 0.0]]),
        np.array([0.0, 1.0]),
        np.array([[3.0], [10.0]]),
        np.array([0.5]),
    ]
    h, y = forward(net, np.array([[1.0, 1.0], [3.0, -1.0]]))
    # First row: 3 and 0. Second row: 1 and -2, which becomes 0.
    np.testing.assert_allclose(h, [[3, 0], [1, 0]])
    np.testing.assert_allclose(y, [[9.5], [3.5]])


def test_backward_against_small_changes():
    net, rng = network(4, 6, 3), np.random.default_rng(1)
    x, g = rng.normal(size=(5, 4)), rng.normal(size=(5, 3))
    before = [w.copy() for w in net]
    got = backward(net, x, forward(net, x)[0], g)
    for a, b in zip(net, before):
        np.testing.assert_array_equal(a, b)
    for a, b in zip(got, slopes(net, lambda: (forward(net, x)[1] * g).sum())):
        assert a.shape == b.shape
        np.testing.assert_allclose(a, b, atol=1e-6)


def batch():
    rng = np.random.default_rng(2)
    return (
        rng.normal(size=(6, 4)),
        rng.normal(size=6),
        rng.normal(size=(6, 4)),
        np.array([0.0, 1.0, 0.0, 0.0, 1.0, 0.0]),
    )


@pytest.mark.parametrize("through", [False, True])
def test_a_step_goes_along_the_right_gradient(through):
    net, (x, r, x_next, done) = network(4, 5, 1), batch()
    fixed = forward(net, x_next)[1][:, 0].copy()

    def loss():
        after = forward(net, x_next)[1][:, 0] if through else fixed
        return (
            (r + 0.8 * (1 - done) * after - forward(net, x)[1][:, 0]) ** 2
        ).mean() / 2

    want, start = slopes(net, loss), loss()
    before = [w.copy() for w in net]
    got = td_step(net, x, r, x_next, done, 0.8, 0.1, through)
    assert type(got) is float and got == pytest.approx(start)
    for w, old, g in zip(net, before, want):
        np.testing.assert_allclose(w, old - 0.1 * g, atol=1e-6)


def test_what_comes_after_the_end_has_no_effect():
    x, r, x_next, done = batch()
    nets = [network(4, 5, 1) for _ in range(2)]
    other = x_next.copy()
    other[done == 1] = 50.0
    for net, y in zip(nets, (x_next, other)):
        td_step(net, x, r, y, done, 0.9, 0.1, True)
    for a, b in zip(*nets):
        np.testing.assert_allclose(a, b)


def split(through, seed):
    A, B, C = np.eye(3)
    net, rng = network(3, 12, 1, seed), None
    net = [w * 0.5 for w in net]
    x, x_next = np.array([A, A, B, C]), np.array([B, C, A, A])
    for _ in range(4000):
        td_step(
            net,
            x,
            np.array([0.0, 0, 1, 0]),
            x_next,
            np.array([0.0, 0, 1, 1]),
            1.0,
            0.1,
            through,
        )
    return forward(net, np.eye(3))[1][:, 0]


def test_with_a_fixed_goal_the_values_are_true():
    np.testing.assert_allclose(split(False, 3), [0.5, 1, 0], atol=0.02)


def test_with_a_goal_that_gives_way_they_are_not():
    np.testing.assert_allclose(split(True, 3), [0.5, 0.75, 0.25], atol=0.02)
