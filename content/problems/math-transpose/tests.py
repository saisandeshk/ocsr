import numpy as np

from _load import load_solution

_module = load_solution(__file__)
bought_together = _module.bought_together
best_partner = _module.best_partner

X = np.array([[1, 1, 0, 0], [1, 1, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0], [0, 0, 1, 0]])


def some(N, D, seed=0):
    return np.random.default_rng(seed).integers(0, 2, size=(N, D))


def test_the_diagonal_counts_each_thing():
    assert np.diag(bought_together(X)).tolist() == [4, 3, 2, 1]


def test_a_row_and_a_column_for_each_thing():
    assert bought_together(some(7, 3)).shape == (3, 3)
    assert bought_together(some(2, 5)).shape == (5, 5)


def test_agrees_with_counting_the_orders():
    T = some(30, 6, seed=1)
    want = [
        [sum(1 for order in T if order[i] and order[j]) for j in range(6)]
        for i in range(6)
    ]
    got = bought_together(T)
    assert got.tolist() == want and np.issubdtype(got.dtype, np.integer)


def test_the_partner_of_each_thing():
    assert [best_partner(X, i) for i in range(4)] == [1, 0, 0, 0]


def test_a_thing_is_not_its_own_partner():
    T = np.array([[0, 1, 0], [0, 1, 0], [0, 1, 1]])
    assert best_partner(T, 1) == 2 and best_partner(T, 2) == 1


def test_among_equal_ones_the_lower_index_wins():
    T = np.array([[1, 1, 1, 1], [0, 0, 1, 1], [1, 0, 0, 0]])
    assert best_partner(T, 1) == 0 and best_partner(T, 0) == 1


def test_never_bought_with_anything():
    T = np.array([[1, 0, 0], [0, 1, 1]])
    assert best_partner(T, 0) == 1 and best_partner(np.zeros((2, 3), dtype=int), 2) == 0


def test_the_table_stays_as_it_was():
    T = X.copy()
    bought_together(T)
    got = best_partner(T, 1)
    assert isinstance(got, int) and np.array_equal(T, X)
