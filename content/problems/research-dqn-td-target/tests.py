import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
exploration, targets, dqn_step = mod.exploration, mod.targets, mod.dqn_step


def test_exploration_goes_down_on_a_line_and_stays():
    got = [exploration(n, 0.8, 0.2, 100) for n in (0, 25, 50, 100, 5000)]
    np.testing.assert_allclose(got, [0.8, 0.65, 0.5, 0.2, 0.2])


def test_targets_by_hand():
    q_next = np.array([[1.0, 4.0, 2.0], [9.0, 8.0, 7.0], [-3.0, -1.0, -2.0]])
    got = targets(np.array([0.5, 2.0, 0.0]), np.array([0.0, 1.0, 0.0]), q_next, 0.5)
    np.testing.assert_allclose(got, [2.5, 2.0, -0.5])


def network(seed, K=3):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=(4, 6)),
        rng.normal(size=6),
        rng.normal(size=(6, K)),
        rng.normal(size=K),
    ]


def run(net, x):
    return np.maximum(0, x @ net[0] + net[1]) @ net[2] + net[3]


def batch(B=8, seed=5):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(B, 4)),
        rng.integers(3, size=B),
        rng.normal(size=B),
        rng.normal(size=(B, 4)),
        (rng.random(B) < 0.3) * 1.0,
    )


def huber(net, frozen, data, gamma, c):
    x, a, r, x_next, done = data
    total = 0.0
    for i in range(len(x)):
        y = r[i] + (0 if done[i] else gamma * max(run(frozen, x_next[i])))
        e = abs(run(net, x[i])[a[i]] - y)
        total += e * e / 2 if e <= c else c * (e - c / 2)
    return total / len(x)


@pytest.mark.parametrize("clip", [0.5, 2.0, 1e6])
def test_a_step_goes_down_the_slope_of_the_loss(clip):
    net, frozen, data = network(0), network(1), batch()
    before, h = [w.copy() for w in net], 1e-6
    want = []
    for w in net:
        g = np.zeros_like(w)
        for i in np.ndindex(w.shape):
            old = w[i]
            w[i] = old + h
            up = huber(net, frozen, data, 0.9, clip)
            w[i] = old - h
            g[i] = (up - huber(net, frozen, data, 0.9, clip)) / (2 * h)
            w[i] = old
        want.append(g)
    loss = dqn_step(net, frozen, data, 0.1, 0.9, clip)
    assert type(loss) is float and loss == pytest.approx(
        huber(before, frozen, data, 0.9, clip)
    )
    for w, old, g in zip(net, before, want):
        np.testing.assert_allclose(w, old - 0.1 * g, atol=1e-6)


def test_the_frozen_network_and_the_batch_stay():
    net, frozen, data = network(0), network(1), batch()
    kept = [w.copy() for w in frozen] + [d.copy() for d in data]
    dqn_step(net, frozen, data, 0.1, 0.9, 1.0)
    for a, b in zip([*frozen, *data], kept):
        np.testing.assert_array_equal(a, b)


def test_an_action_that_was_not_taken_keeps_its_own_weights():
    net, frozen, (x, a, r, x_next, done) = network(0), network(1), batch()
    before = [w.copy() for w in net]
    dqn_step(net, frozen, (x, np.full(8, 1), r, x_next, done), 0.1, 0.9, 1.0)
    for k in (0, 2):
        np.testing.assert_array_equal(net[2][:, k], before[2][:, k])
        assert net[3][k] == before[3][k]
    assert net[3][1] != before[3][1]


def test_one_huge_error_pulls_no_harder_than_the_limit():
    moved = []
    for r in (50.0, 5000.0):
        net, frozen, (x, a, _, x_next, done) = network(0), network(1), batch(B=1)
        old = net[3].copy()
        dqn_step(net, frozen, (x, a, np.array([r]), x_next, done), 0.1, 0.9, 1.0)
        moved.append(np.abs(net[3] - old).max())
    np.testing.assert_allclose(moved, [0.1, 0.1])
