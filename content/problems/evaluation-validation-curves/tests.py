import numpy as np

from _load import load_solution

_module = load_solution(__file__)
degree_errors, simplest_good_one = _module.degree_errors, _module.simplest_good_one


def test_the_error_of_a_constant():
    # The mean of 1, 2 and 6 is 3. On the test rows it is off by 1 and 2.
    x, y = np.arange(5.0), np.array([1.0, 2, 6, 4, 5])
    got = degree_errors(x, y, [0], [(np.array([0, 1, 2]), np.array([3, 4]))])
    assert got.shape == (1, 1) and np.isclose(got[0, 0], 2.5)


def test_a_line_fits_a_line():
    x = np.linspace(0, 1, 9)
    folds = [(np.arange(3, 9), np.arange(3)), (np.arange(6), np.arange(6, 9))]
    got = degree_errors(x, 3 * x - 2, [0, 1, 2], folds)
    assert got.shape == (3, 2) and np.all(got[0] > 0.1) and np.allclose(got[1:], 0)


def test_random_folds_against_least_squares():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(-1, 1, 30), rng.normal(size=30)
    rows = rng.permutation(30)
    folds = [(rows[7:], rows[:7]), (rows[:20], rows[20:]), (rows[5:], rows[:5])]
    got = degree_errors(x, y, [3, 1], folds)
    for i, degree in enumerate((3, 1)):
        for j, (train, test) in enumerate(folds):
            powers = np.vander(x, degree + 1)
            w = np.linalg.lstsq(powers[train], y[train], rcond=None)[0]
            assert np.isclose(got[i, j], np.mean((powers[test] @ w - y[test]) ** 2))


def test_the_rule_by_hand():
    # Means 5, 2.4, 2, 3. The best row has the standard deviation 1 and the standard
    # error 1/sqrt(3) = 0.577.
    errors = np.array([[4.0, 5, 6], [2.4, 2.4, 2.4], [1, 2, 3], [3, 3, 3]])
    assert simplest_good_one(errors) == (2, 1)


def test_the_limit_divides_by_the_right_numbers():
    # The best row: mean 2, standard deviation 2 / sqrt(3) = 1.155,
    # standard error 0.577 for four folds.
    best = [1.0, 1, 3, 3]
    for mean, chosen in ((2.57, 0), (2.59, 1), (3.0, 1)):
        assert simplest_good_one(np.array([[mean] * 4, best])) == (1, chosen)


def test_the_spread_of_the_best_row_counts():
    # The first row jumps a lot, and that does not help it.
    errors = np.array([[0.0, 6.0], [1.9, 2.1]])
    assert simplest_good_one(errors) == (1, 1)


def test_a_simple_winner_stays():
    errors = np.array([[1.0, 2.0], [1.1, 2.1], [5.0, 5.0]])
    got = simplest_good_one(errors)
    assert got == (0, 0) and all(type(i) is int for i in got)


def test_equal_means_go_to_the_first():
    assert simplest_good_one(np.array([[3.0, 3], [1, 1], [1, 1]])) == (1, 1)


def test_nothing_that_is_passed_in_changes():
    x, y = np.arange(6.0), np.arange(6.0) ** 2
    errors = degree_errors(
        x,
        y,
        range(3),
        [(np.arange(4), np.arange(4, 6)), (np.arange(2, 6), np.arange(2))],
    )
    before = errors.copy()
    simplest_good_one(errors)
    assert np.array_equal(errors, before) and np.array_equal(x, np.arange(6.0))
