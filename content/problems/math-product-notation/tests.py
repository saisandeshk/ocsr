from fractions import Fraction

import numpy as np

from _load import load_solution

scientific_product = load_solution(__file__).scientific_product


def off(factors):
    """How far the result is from the exact product, as a share of it.

    Its form is checked too.
    """
    m, e = scientific_product(factors)
    assert isinstance(e, int) and 1 <= abs(m) < 10, (m, e)
    exact = Fraction(1)
    for f in factors:
        exact *= Fraction(f)
    return abs(Fraction(m) * Fraction(10) ** e / exact - 1)


def test_a_small_product_by_hand():
    m, e = scientific_product([2.0, 3.0, 7.0])
    assert np.isclose(m, 4.2) and e == 1


def test_exactly_ten_is_one_times_ten():
    m, e = scientific_product([2.0, 5.0])
    assert np.isclose(m, 1.0) and e == 1


def test_below_one_the_exponent_is_negative():
    m, e = scientific_product([0.5, 0.05])
    assert np.isclose(m, 2.5) and e == -2


def test_no_factor_at_all_gives_one():
    assert scientific_product([]) == (1.0, 0)


def test_a_zero_wins_wherever_it_stands():
    for factors in ([0.0, 5.0], [5.0, 0.0, 7.0], [1e-200] * 5 + [0.0]):
        assert scientific_product(factors) == (0.0, 0), factors


def test_negative_factors_give_their_sign():
    assert off([-3.0, 40.0, 0.5]) < 1e-9
    assert (
        scientific_product([-3.0, 40.0])[0] < 0 < scientific_product([-3.0, -40.0])[0]
    )


def test_far_below_the_smallest_float():
    assert off([0.1] * 400) < 1e-9
    assert off([0.37] * 3000) < 1e-9


def test_far_above_the_largest_float():
    assert off(list(range(1, 400))) < 1e-9


def test_a_single_factor_can_move_the_point_by_hundreds_of_places():
    assert off([3e-200, 7e-200, 2e250, 1.5e-300, 9e299]) < 1e-9


def test_large_and_small_ones_in_any_order():
    factors = (10 ** np.random.default_rng(0).uniform(-30, 30, size=500)).tolist()
    assert off(factors) < 1e-9 and off(sorted(factors)) < 1e-9
