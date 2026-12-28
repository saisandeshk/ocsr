from fractions import Fraction
from itertools import combinations

import pytest

from _load import load_solution

_module = load_solution(__file__)
choose = _module.choose
chance = _module.chance


def test_small_numbers_counted_by_hand():
    # Pairs of a, b, c, d: ab, ac, ad, bc, bd, cd.
    got = choose(4, 2)
    assert got == 6 and isinstance(got, int)


def test_nothing_and_everything_can_be_chosen_in_one_way():
    assert [choose(n, 0) for n in range(5)] == [1] * 5
    assert [choose(n, n) for n in range(5)] == [1] * 5


def test_more_than_there_are_cannot_be_chosen():
    assert choose(3, 4) == 0 and choose(0, 1) == 0 and choose(3, 10) == 0


def test_agrees_with_a_list_of_all_choices():
    for n in range(9):
        for k in range(n + 1):
            assert choose(n, k) == len(list(combinations(range(n), k))), (n, k)


def test_every_entry_is_the_sum_of_the_two_above_it():
    for n in (30, 100, 301):
        for k in (1, 7, n // 2, n - 1):
            assert choose(n, k) == choose(n - 1, k - 1) + choose(n - 1, k), (n, k)


def test_large_numbers_are_exact():
    assert choose(100_000, 3) == 166_661_666_700_000
    assert sum(choose(200, k) for k in range(201)) == 2**200


def test_a_small_lottery_counted_in_full():
    mine = {0, 1, 2}
    draws = list(combinations(range(8), 3))
    for right in range(4):
        want = sum(len(mine & set(draw)) == right for draw in draws) / len(draws)
        assert chance(8, 3, right) == pytest.approx(want)


def test_all_chances_together_are_one():
    got = [chance(49, 6, right) for right in range(7)]
    assert sum(got) == pytest.approx(1) and got[6] == pytest.approx(1 / 13_983_816)


def test_overlaps_that_cannot_happen():
    # 4 out of 5: at least 3 have to be right.
    assert [chance(5, 4, right) for right in range(5)] == pytest.approx(
        [0, 0, 0, 0.8, 0.2]
    )


def test_counts_that_no_float_can_hold():
    p = Fraction(1)
    for i in range(500):
        p *= Fraction((1000 - i) ** 2, (i + 1) ** 2)
    for i in range(1000):
        p *= Fraction(i + 1, 2000 - i)
    assert chance(2000, 1000, 500) == pytest.approx(float(p), rel=1e-12)
