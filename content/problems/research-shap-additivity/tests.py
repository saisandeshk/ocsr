import numpy as np

from _load import load_solution

sampled_shares = load_solution(__file__).sampled_shares


def mix(Z):
    return Z[:, 0] * Z[:, 1] + np.sin(Z[:, 2]) * Z[:, 0] - Z[:, 3]


def test_a_sum_is_exact_after_one_walk():
    f = lambda Z: Z @ np.array([2.0, -1.0, 0.5])
    shares, base = sampled_shares(
        f,
        np.array([1.0, 2.0, 4.0]),
        np.array([[1.0, 1.0, 0.0]]),
        1,
        np.random.default_rng(0),
    )
    assert np.allclose(shares, [0, -1, 2]) and base == 1.0


def test_the_shares_and_the_base_give_the_prediction():
    rng = np.random.default_rng(1)
    x, background = rng.normal(size=4), rng.normal(size=(20, 4))
    for runs in (1, 2, 37):
        shares, base = sampled_shares(mix, x, background, runs, rng)
        assert np.isclose(base + shares.sum(), mix(x[None])[0])


def test_each_run_asks_the_model_once_with_the_whole_walk():
    tables = []

    def f(Z):
        tables.append(Z.copy())
        return Z.sum(axis=1)

    x, row = np.array([10.0, 20.0, 30.0]), np.array([[1.0, 2.0, 3.0]])
    sampled_shares(f, x, row, 5, np.random.default_rng(2))
    assert len(tables) == 5 and len({t.tobytes() for t in tables}) > 1
    for t in tables:
        assert (
            t.shape == (4, 3)
            and np.array_equal(t[0], row[0])
            and np.array_equal(t[-1], x)
        )
        assert np.array_equal((t == x).sum(axis=1), [0, 1, 2, 3])
        assert np.all(np.diff((t == x).astype(int), axis=0) >= 0), (
            "a feature that is switched on stays on"
        )


def test_a_change_belongs_to_the_feature_that_was_set():
    rng, twin = np.random.default_rng(3), np.random.default_rng(3)
    x, background = (
        np.random.default_rng(4).normal(size=(6, 4))[0],
        np.random.default_rng(5).normal(size=(6, 4)),
    )
    got, base = sampled_shares(mix, x, background, 9, rng)
    want, start = np.zeros(4), 0.0
    for _ in range(9):
        z = background[twin.integers(6)].copy()
        before = mix(z[None])[0]
        start += before
        for i in twin.permutation(4):
            z[i] = x[i]
            now = mix(z[None])[0]
            want[i] += now - before
            before = now
    assert np.allclose(got, want / 9) and np.isclose(base, start / 9)


def test_many_walks_come_close_to_the_exact_shares():
    f = lambda Z: Z[:, 0] + 2 * Z[:, 1] + 4 * Z[:, 0] * Z[:, 1]
    shares, _ = sampled_shares(
        f, np.ones(3), np.zeros((1, 3)), 4000, np.random.default_rng(6)
    )
    assert np.allclose(shares, [3, 4, 0], atol=0.12)


def test_the_background_is_used_as_a_whole():
    background = np.arange(8.0)[:, None]
    _, base = sampled_shares(
        lambda Z: Z[:, 0], np.array([0.0]), background, 4000, np.random.default_rng(7)
    )
    assert abs(base - 3.5) < 0.15


def test_nothing_that_was_passed_in_is_changed():
    x, background = np.ones(4), np.zeros((3, 4))
    sampled_shares(mix, x, background, 5, np.random.default_rng(8))
    assert x.tolist() == [1] * 4 and not background.any()
