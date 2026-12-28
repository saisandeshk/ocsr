import numpy as np

from _load import load_solution

zero_step = load_solution(__file__).zero_step


def adam(w, g, m, v, t):
    """Adam as in the paper, one weight after the other."""
    out = np.array([[0.0, 0.0, 0.0]] * len(w)).reshape(-1, 3)
    for i in range(len(w)):
        a, b = 0.9 * m[i] + 0.1 * g[i], 0.999 * v[i] + 0.001 * g[i] ** 2
        out[i] = (
            w[i] - 0.001 * (a / (1 - 0.9**t)) / (np.sqrt(b / (1 - 0.999**t)) + 1e-8),
            a,
            b,
        )
    return out[:, 0], out[:, 1], out[:, 2]


def slices(x, N):
    return np.array_split(x, N)


def empty(D, N):
    return [(np.zeros(len(s)), np.zeros(len(s))) for s in slices(np.zeros(D), N)]


def test_a_single_gpu_does_ordinary_adam():
    w, g = np.array([1.0, -2.0, 3.0]), np.array([[0.5, 0.0, -4.0]])
    new, [(m, v)] = zero_step(w, g, empty(3, 1), t=1)
    want = adam(w, g[0], np.zeros(3), np.zeros(3), 1)
    assert (
        np.allclose(new, want[0])
        and np.allclose(m, want[1])
        and np.allclose(v, want[2])
    )


def test_the_gradients_are_averaged_over_the_gpus():
    # The average is 1, so m is 0.1 and v is 0.001 everywhere.
    _, states = zero_step(
        np.zeros(4), np.array([[3.0] * 4, [-1.0] * 4]), empty(4, 2), t=1
    )
    for m, v in states:
        assert np.allclose(m, [0.1, 0.1]) and np.allclose(v, [0.001, 0.001])


def test_each_gpu_keeps_only_its_slice():
    new, states = zero_step(np.zeros(11), np.ones((4, 11)), empty(11, 4), t=1)
    assert new.shape == (11,)
    assert [(m.shape, v.shape) for m, v in states] == [((3,), (3,))] * 3 + [
        ((2,), (2,))
    ]


def test_many_steps_agree_with_one_gpu_that_keeps_everything():
    rng = np.random.default_rng(0)
    D, N = 13, 5
    w = alone = rng.normal(size=D)
    states, m, v = empty(D, N), np.zeros(D), np.zeros(D)
    for t in range(1, 21):
        grads = rng.normal(size=(N, D))
        w, states = zero_step(w, grads, states, t)
        alone, m, v = adam(alone, grads.mean(axis=0), m, v, t)
    assert np.allclose(w, alone, rtol=1e-12, atol=0)
    assert np.allclose(np.concatenate([s[0] for s in states]), m)
    assert np.allclose(np.concatenate([s[1] for s in states]), v)


def test_more_gpus_than_weights():
    g = np.arange(8.0).reshape(4, 2)
    new, states = zero_step(np.ones(2), g, empty(2, 4), t=1)
    assert np.allclose(
        new, adam(np.ones(2), g.mean(axis=0), np.zeros(2), np.zeros(2), 1)[0]
    )
    assert [len(m) for m, _ in states] == [1, 1, 0, 0]


def test_nothing_that_was_passed_in_is_changed():
    rng = np.random.default_rng(1)
    w, g, states = (
        rng.normal(size=6),
        rng.normal(size=(2, 6)),
        [(np.ones(3), np.ones(3)), (np.ones(3), np.ones(3))],
    )
    before = [a.copy() for a in (w, g, *states[0], *states[1])]
    zero_step(w, g, states, t=3)
    assert all(
        np.array_equal(a, b) for a, b in zip((w, g, *states[0], *states[1]), before)
    )
