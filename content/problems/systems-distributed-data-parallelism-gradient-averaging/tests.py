import numpy as np

from _load import load_solution

mod = load_solution(__file__)
shares, local_step, combine = mod.shares, mod.local_step, mod.combine


def some(N, D=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=D), rng.normal(size=(N, D)), rng.normal(size=N)


def full(w, X, y):
    return sum(2 * (x @ w - t) * x for x, t in zip(X, y)) / len(y)


def test_the_parts_cover_all_rows_in_order():
    for n, k in ((10, 3), (12, 4), (7, 7), (100, 9), (1, 1)):
        rows = [list(range(n))[s] for s in shares(n, k)]
        assert len(rows) == k and sum(rows, []) == list(range(n))


def test_the_sizes_differ_by_at_most_one():
    assert [s.stop - s.start for s in shares(11, 4)] == [3, 3, 3, 2]
    assert [s.stop - s.start for s in shares(8, 4)] == [2, 2, 2, 2]


def test_more_workers_than_rows():
    assert [s.stop - s.start for s in shares(2, 5)] == [1, 1, 0, 0, 0]


def test_a_message_is_a_sum_and_a_count():
    w, X, y = some(5)
    total, rows = local_step(w, X, y)
    assert (
        rows == 5 and np.allclose(total, 5 * full(w, X, y)) and total.shape == w.shape
    )


def test_a_worker_without_rows_sends_zeros():
    w, X, y = some(5)
    total, rows = local_step(w, X[5:], y[5:])
    assert rows == 0 and np.array_equal(total, np.zeros(3))


def test_unequal_shares_give_the_step_of_the_whole_batch():
    w, X, y = some(23)
    for k in (1, 2, 3, 5, 23, 30):
        got = combine([local_step(w, X[s], y[s]) for s in shares(23, k)])
        assert np.allclose(got, full(w, X, y))


def test_a_very_small_share_counts_little():
    w, X, y = some(21)
    X[20] *= 100
    got = combine([local_step(w, X[:20], y[:20]), local_step(w, X[20:], y[20:])])
    assert np.allclose(got, full(w, X, y))


def test_nothing_that_was_passed_in_is_changed():
    w, X, y = some(6)
    messages = [local_step(w, X[s], y[s]) for s in shares(6, 2)]
    before = [t.copy() for t, _ in messages]
    combine(messages)
    assert all(np.array_equal(a, b) for a, (b, _) in zip(before, messages))
