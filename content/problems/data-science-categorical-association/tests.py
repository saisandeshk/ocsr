import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
count_pairs, cramers_v = mod.count_pairs, mod.cramers_v


def test_the_table_counts_every_row():
    a = np.array(["y", "x", "y", "y"])
    b = np.array([2, 1, 2, 3])
    assert count_pairs(a, b).tolist() == [[1, 0, 0], [0, 2, 1]]


def test_the_values_stand_in_sorted_order():
    assert count_pairs(np.array([10, 2, 10]), np.array(["b", "a", "a"])).tolist() == [
        [1, 0],
        [1, 1],
    ]


def test_independent_columns_give_nothing():
    a, b = np.repeat(["p", "q"], 6), np.tile(["u", "v", "w"], 4)
    assert math.isclose(cramers_v(a, b), 0, abs_tol=1e-9)


def test_a_column_that_gives_the_other_away():
    a = np.array(["cat", "dog", "ant", "cat", "bee", "dog"])
    b = np.array([4, 4, 6, 4, 6, 4])
    assert math.isclose(cramers_v(a, b), 1) and math.isclose(cramers_v(b, a), 1)


def test_a_table_by_hand():
    # Counts [[8, 2], [4, 6]]: expected 6 and 4 in each row,
    # chi2 = 4/6 + 4/4 + 4/6 + 4/4 = 10/3.
    a = np.repeat(["m", "n"], 10)
    b = np.array(["s"] * 8 + ["t"] * 2 + ["s"] * 4 + ["t"] * 6)
    assert math.isclose(cramers_v(a, b), math.sqrt(10 / 3 / 20))


def test_the_smaller_side_sets_the_scale():
    # Three values against four, by the formula, written as loops.
    rng = np.random.default_rng(0)
    a, b = rng.integers(0, 3, 200), rng.integers(0, 4, 200)
    b[:80] = a[:80]
    chi2 = 0.0
    for i in range(3):
        for j in range(4):
            expected = (a == i).sum() * (b == j).sum() / 200
            chi2 += (((a == i) & (b == j)).sum() - expected) ** 2 / expected
    assert math.isclose(cramers_v(a, b), math.sqrt(chi2 / 200 / 2))


def test_twice_the_same_data_changes_nothing():
    rng = np.random.default_rng(1)
    a, b = rng.integers(0, 3, 50), rng.integers(0, 3, 50)
    assert math.isclose(cramers_v(np.tile(a, 2), np.tile(b, 2)), cramers_v(a, b))


def test_a_single_value_says_nothing():
    assert cramers_v(np.array(["x", "x", "x"]), np.array([1, 2, 3])) == 0
    assert cramers_v(np.array([1]), np.array([1])) == 0
