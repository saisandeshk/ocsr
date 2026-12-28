import numpy as np

from _load import load_solution

mod = load_solution(__file__)
thin_out, make_rare = mod.thin_out, mod.make_rare


def some(n=20_000, share=0.03, seed=0):
    return (np.random.default_rng(seed).random(n) < share).astype(int)


def test_every_positive_stays():
    y = some()
    rows = thin_out(y, 0.05, np.random.default_rng(1))
    assert y[rows].sum() == y.sum()


def test_the_right_share_of_the_negatives_stays():
    y = some()
    for keep in (0.05, 0.5):
        rows = thin_out(y, keep, np.random.default_rng(2))
        assert abs((y[rows] == 0).sum() / (y == 0).sum() - keep) < 0.02


def test_the_rows_come_in_order_and_only_once():
    rows = thin_out(some(500), 0.4, np.random.default_rng(3))
    assert (
        rows.ndim == 1
        and np.issubdtype(rows.dtype, np.integer)
        and np.all(np.diff(rows) > 0)
    )


def test_which_negatives_stay_is_left_to_chance():
    y = some(2000)
    a, b, c = (
        set(thin_out(y, 0.3, np.random.default_rng(s)).tolist()) for s in (1, 1, 2)
    )
    assert a == b and a != c
    first = sum(i < 1000 and y[i] == 0 for i in a) / sum(y[i] == 0 for i in a)
    assert 0.4 < first < 0.6


def test_with_all_rows_nothing_changes():
    y, p = some(300), np.array([0.0, 0.2, 0.7, 1.0])
    assert np.array_equal(thin_out(y, 1.0, np.random.default_rng(0)), np.arange(300))
    assert np.allclose(make_rare(p, 1.0), p)


def test_the_odds_are_put_right():
    p = np.array([0.5, 0.75, 0.2])
    assert np.allclose(make_rare(p, 0.1), [0.1 / 1.1, 0.3 / 1.3, 0.025 / 1.025])


def test_nothing_and_everything_stay_as_they_are():
    with np.errstate(all="raise"):
        assert np.allclose(make_rare(np.array([0.0, 1.0]), 0.01), [0, 1])


def test_the_order_of_the_rows_is_kept():
    p = np.random.default_rng(4).random(200)
    assert np.array_equal(np.argsort(make_rare(p, 0.03)), np.argsort(p))


def test_the_real_shares_come_back():
    rng = np.random.default_rng(5)
    kind = rng.integers(0, 3, 300_000)
    truth = np.array([0.002, 0.01, 0.05])
    y = (rng.random(300_000) < truth[kind]).astype(int)
    rows = thin_out(y, 0.1, rng)
    learned = np.array([y[rows][kind[rows] == k].mean() for k in range(3)])
    assert np.all(learned > 5 * truth) and np.allclose(
        make_rare(learned, 0.1), truth, rtol=0.15
    )
