import numpy as np

from _load import load_solution

mod = load_solution(__file__)
most_sure, co_train = mod.most_sure, mod.co_train


def two(p):
    p = np.array(p)
    return np.column_stack([1 - p, p])


def views(seed, N=200, D=4, apart=0.9):
    rng = np.random.default_rng(seed)
    truth = np.arange(N) % 2
    A, B = rng.normal(size=(2, N, D)) + np.where(truth, apart, -apart)[:, None] * (
        np.arange(D) < 2
    )
    return A, B, truth


def test_the_surest_of_each_class():
    zeros, ones = most_sure(two([0.9, 0.2, 0.6, 0.05, 0.99]), 2)
    assert zeros.tolist() == [3, 1] and ones.tolist() == [4, 0]


def test_equal_ones_come_in_their_order():
    zeros, ones = most_sure(two([0.0, 1.0, 0.0, 1.0, 0.0, 1.0]), 2)
    assert zeros.tolist() == [0, 2] and ones.tolist() == [1, 3]


def test_a_row_is_never_given_to_both():
    zeros, ones = most_sure(two([0.3, 0.8, 0.5]), 3)
    assert zeros.tolist() == [0, 2] and ones.tolist() == [1]
    zeros, ones = most_sure(two([0.9]), 5)
    assert zeros.tolist() == [] and ones.tolist() == [0]
    # Row 0 is the first of the zeros and the second of the ones.
    zeros, ones = most_sure(two([0.5, 0.5, 0.9]), 2)
    assert zeros.tolist() == [0, 1] and ones.tolist() == [2]


def test_one_round_by_hand():
    # View A is sure of the ends, view B then of rows 2 and 3.
    A = np.array([[0.0], [10.0], [4.9], [5.1], [-3.0], [14.0]])
    B = np.array([[0.0], [10.0], [-1.0], [12.0], [4.0], [6.0]])
    y = np.array([0, 1, -1, -1, -1, -1])
    assert co_train(A, B, y, 1, 1).tolist() == [0, 1, 0, 1, 0, 1]


def test_the_second_view_learns_from_the_first():
    # Without what A has said, B would take the row at 5.4 for a 1.
    A = np.array([[0.0], [10.0], [-9.0], [5.0], [5.0]])
    B = np.array([[0.0], [10.0], [9.0], [5.4], [30.0]])
    y = np.array([0, 1, -1, -1, -1])
    # A labels row 2 with 0 and the first of the two at 5 with 1.
    # B has the last one left.
    assert co_train(A, B, y, 1, 1).tolist() == [0, 1, 0, 1, 1]


def test_given_labels_stay_and_the_array_too():
    A, B, truth = views(0)
    y = np.where(np.arange(200) < 10, 1 - truth, -1)
    copy = y.copy()
    got = co_train(A, B, y, 5, 3)
    assert (
        np.array_equal(got[:10], y[:10])
        and np.array_equal(y, copy)
        and (got >= 0).sum() == 10 + 5 * 2 * 6
    )


def test_it_stops_when_every_row_has_a_label():
    A, B, truth = views(1, N=30)
    y = np.where(np.arange(30) < 4, truth, -1)
    got = co_train(A, B, y, 1000, 4)
    assert (got >= 0).all() and co_train(A, B, got, 3, 2).tolist() == got.tolist()


def test_two_views_teach_each_other_and_one_misleads_itself():
    alone, together = [], []
    for seed in range(10):
        rng, truth = np.random.default_rng(seed), np.arange(200) % 2
        A, B = rng.normal(size=(2, 200, 2))
        for V in (A, B):
            V[:, 0] += 3 * truth - 1.5
            V[:, 1] += 4 * rng.integers(0, 2, size=200) - 2
        y = np.where(np.arange(200) < 8, truth, -1)
        alone.append((co_train(A, A, y, 30, 2) == truth).mean())
        together.append((co_train(A, B, y, 30, 2) == truth).mean())
    assert np.mean(together) > 0.8 and np.mean(alone) < 0.7
