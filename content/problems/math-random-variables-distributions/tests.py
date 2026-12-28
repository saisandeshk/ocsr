from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb

import pytest

from _load import load_solution

_module = load_solution(__file__)
combine = _module.combine
chance = _module.chance

DIE = {n: Fraction(1, 6) for n in range(1, 7)}


def test_two_coins_can_agree_in_two_ways():
    coin = {"heads": Fraction(1, 2), "tails": Fraction(1, 2)}
    got = combine(coin, coin, lambda a, b: a == b)
    assert got == {True: Fraction(1, 2), False: Fraction(1, 2)}


def test_the_sum_of_two_dice_counted_by_hand():
    two = combine(DIE, DIE, lambda a, b: a + b)
    ways = [1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1]
    assert two == {n: Fraction(w, 36) for n, w in zip(range(2, 13), ways)}


def test_which_one_comes_first_matters():
    a, b = (
        {10: Fraction(1, 3), 20: Fraction(2, 3)},
        {1: Fraction(1, 4), 2: Fraction(3, 4)},
    )
    assert combine(a, b, lambda x, y: x - y) == {
        9: Fraction(1, 12),
        8: Fraction(1, 4),
        19: Fraction(1, 6),
        18: Fraction(1, 2),
    }


def test_results_can_be_combined_again():
    three = combine(combine(DIE, DIE, lambda a, b: a + b), DIE, lambda a, b: a + b)
    want = Counter(sum(throw) for throw in product(range(1, 7), repeat=3))
    assert three == {n: Fraction(w, 216) for n, w in want.items()}


def test_many_unfair_coins_give_the_binomial_distribution():
    p, total = 0.3, {0: 1.0}
    for _ in range(12):
        total = combine(total, {1: p, 0: 1 - p}, lambda a, b: a + b)
    assert len(total) == 13
    for k in range(13):
        assert total[k] == pytest.approx(comb(12, k) * p**k * (1 - p) ** (12 - k)), k


def test_the_chance_adds_up_all_values_that_fit():
    assert chance(DIE, lambda n: n % 2 == 0) == Fraction(1, 2)
    assert chance(DIE, lambda n: n > 6) == 0 and chance(DIE, lambda n: True) == 1
    assert chance(
        {"rain": 0.2, "snow": 0.1, "sun": 0.7}, lambda w: w != "sun"
    ) == pytest.approx(0.3)


def test_a_certain_value_changes_only_the_names():
    assert combine(DIE, {100: 1}, lambda a, b: a + b) == {
        n + 100: Fraction(1, 6) for n in range(1, 7)
    }


def test_the_distributions_stay_as_they_were():
    X, Y = dict(DIE), {0: Fraction(1, 2), 1: Fraction(1, 2)}
    combine(X, Y, lambda a, b: a)
    assert X == DIE and Y == {0: Fraction(1, 2), 1: Fraction(1, 2)}
