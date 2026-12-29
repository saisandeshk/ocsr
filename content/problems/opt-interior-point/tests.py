import numpy as np
import pytest
from scipy.optimize import linprog

from _load import load_solution

mod = load_solution(__file__)
gap, newton_step, solve = mod.gap, mod.newton_step, mod.solve

A = np.array([[5.0, 2.0], [2.0, 3.0], [-1.0, 0.0], [0.0, -1.0]])
B, C = np.array([40.0, 27.0, 0.0, 0.0]), np.array([19.0, 12.0])


def random_program(rng, m, n):
    """One with an allowed plan and with prices, so that it has a best plan."""
    A = rng.normal(size=(m, n))
    b = A @ (5 * rng.normal(size=n)) + rng.uniform(0, 2, m)
    return A, b, A.T @ rng.uniform(0, 1, m)


def check(A, b, c, value):
    before = A.copy(), b.copy(), c.copy()
    x, prices, steps = solve(A, b, c)
    assert all((now == old).all() for now, old in zip((A, b, c), before))
    size = 1 + abs(value)
    assert (A @ x <= b + 1e-6).all() and (prices >= -1e-6).all()
    np.testing.assert_allclose(A.T @ prices, c, atol=1e-6)
    assert abs(c @ x - value) < 1e-6 * size and abs(b @ prices - value) < 1e-6 * size
    assert 0 < steps <= 40
    return x, prices


def test_the_gap_compares_a_plan_with_the_bound_of_the_prices():
    assert gap(A, B, C, np.array([6.0, 5.0]), np.array([3.0, 2, 0, 0])) == 0
    assert gap(A, B, C, np.array([1.0, 1.0]), np.array([3.0, 2, 0, 0])) == 143
    assert gap(A, B, C, np.array([6.0, 5.0]), np.array([6.0, 0, 11, 0])) == 66
    assert type(gap(A, B, C, np.zeros(2), np.array([3.0, 2, 0, 0]))) is float


def test_no_gap_without_an_allowed_plan_and_a_proof():
    good = np.array([3.0, 2, 0, 0])
    assert gap(A, B, C, np.array([8.0, 1.0]), good) == np.inf
    assert gap(A, B, C, np.array([-1.0, 1.0]), good) == np.inf
    assert gap(A, B, C, np.array([1.0, 1.0]), np.array([3.1, 2, 0, 0])) == np.inf
    assert gap(A, B, C, np.array([1.0, 1.0]), np.array([3.8, 0, 0, -4.4])) == np.inf


def test_a_newton_step_solves_the_three_equations():
    rng = np.random.default_rng(0)
    for m, n in ((4, 2), (9, 3), (12, 11)):
        A, b, c = random_program(rng, m, n)
        x, s, prices = (
            rng.normal(size=n),
            rng.uniform(0.1, 3, m),
            rng.uniform(0.1, 3, m),
        )
        dx, ds, dprices = newton_step(A, b, c, x, s, prices, target=0.7)
        np.testing.assert_allclose(A.T @ (prices + dprices), c, atol=1e-8)
        np.testing.assert_allclose(A @ (x + dx) + s + ds, b, atol=1e-8)
        np.testing.assert_allclose(
            s * prices + s * dprices + prices * ds, 0.7, atol=1e-8
        )


def test_the_bakery_makes_six_trays_and_five():
    x, prices = check(A, B, C, 174)
    np.testing.assert_allclose(x, [6, 5], atol=1e-6)
    np.testing.assert_allclose(prices, [3, 2, 0, 0], atol=1e-6)


def test_a_program_in_which_zero_is_not_allowed():
    A = np.array([[-1.0, -1.0], [1.0, 0.0], [0.0, 1.0], [-1.0, 1.0]])
    b, c = np.array([-3.0, 10.0, 10.0, -2.0]), np.array([-2.0, -1.0])
    x, _ = check(A, b, c, -5.5)
    np.testing.assert_allclose(x, [2.5, 0.5], atol=1e-6)


def test_a_whole_edge_can_be_best():
    x, _ = check(A, B, np.array([50.0, 20.0]), 400)
    assert 6 - 1e-6 <= x[0] <= 8 + 1e-6 and abs(5 * x[0] + 2 * x[1] - 40) < 1e-5


def test_more_constraints_than_needed_meet_in_a_corner():
    more = np.vstack([A, [[1.0, 1.0], [7.0, 5.0], [1.0, 0.0]]])
    check(more, np.append(B, [11.0, 67.0, 6.0]), C, 174)


def test_random_programs_agree_with_scipy():
    rng = np.random.default_rng(1)
    for m, n in ((3, 1), (5, 3), (30, 10), (60, 50), (150, 60)):
        for _ in range(3):
            A, b, c = random_program(rng, m, n)
            right = linprog(-c, A_ub=A, b_ub=b, bounds=(None, None))
            check(A, b, c, -right.fun)


def test_programs_without_a_best_plan_are_reported():
    with np.errstate(all="ignore"):
        with pytest.raises(ValueError):
            solve(
                np.array([[-1.0, 1.0], [-1.0, 0.0], [0.0, -1.0]]),
                np.array([2.0, 0, 0]),
                np.ones(2),
            )
        with pytest.raises(ValueError):
            solve(np.array([[1.0], [-1.0]]), np.array([2.0, -4.0]), np.ones(1))
