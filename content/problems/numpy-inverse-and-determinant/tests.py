import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
condition_number = _module.condition_number
digits_left = _module.digits_left

NEARLY_ONE = np.array([[1.0, 1.0], [1.0, 1.0001]])


def test_two_rows_by_hand():
    # The inverse is [[-2, 1], [1.5, -0.5]]: 7 times 3.
    got = condition_number(np.array([[1.0, 2.0], [3.0, 4.0]]))
    assert np.isclose(got, 21) and isinstance(got, float)


def test_rows_are_added_and_not_columns():
    # The largest row adds up to 11, in the inverse too.
    # The largest column would give 21.
    A = np.array([[1.0, 0.0, 0.0], [10.0, 1.0, 0.0], [10.0, 0.0, 1.0]])
    assert np.isclose(condition_number(A), 121)


def test_the_best_matrices_have_one():
    for A in (np.eye(3), 1e-4 * np.eye(20), np.array([[0.0, -7.0], [7.0, 0.0]])):
        assert np.isclose(condition_number(A), 1)


def test_other_units_change_nothing():
    A = np.random.default_rng(0).normal(size=(5, 5))
    assert np.isclose(condition_number(A), condition_number(1000 * A))


def test_without_an_inverse_it_is_infinite():
    A = np.array([[1.0, 2.0], [2.0, 4.0]])
    assert condition_number(A) == math.inf and digits_left(A, 16) == 0


def test_each_factor_of_ten_costs_a_digit():
    for k in range(6):
        assert np.isclose(digits_left(np.diag([1.0, 10.0**k]), 8), 8 - k)


def test_never_less_than_no_digit():
    assert digits_left(np.diag([1.0, 1e9]), 4) == 0


def test_no_solution_moves_farther_than_it_says():
    rng = np.random.default_rng(1)
    for A in (NEARLY_ONE, rng.normal(size=(4, 4)), np.vander([1.0, 1.1, 1.2, 1.3])):
        kappa = condition_number(A)
        for _ in range(50):
            b = rng.normal(size=len(A))
            db = 1e-6 * rng.choice([-1, 1], size=len(A))
            x, dx = np.linalg.solve(A, b), np.linalg.solve(A, db)
            assert np.abs(dx).max() / np.abs(x).max() <= kappa * 1e-6 / np.abs(
                b
            ).max() * (1 + 1e-6)


def test_the_matrix_stays_as_it_was():
    A = NEARLY_ONE.copy()
    digits_left(A, 6)
    assert np.array_equal(A, NEARLY_ONE)
