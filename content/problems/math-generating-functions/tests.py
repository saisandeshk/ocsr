from itertools import product
from math import comb

from _load import load_solution

_module = load_solution(__file__)
multiply = _module.multiply
ways = _module.ways


def by_listing(amount, coins):
    """Counts by trying every number of each coin."""
    return sum(
        sum(n * c for n, c in zip(numbers, coins)) == amount
        for numbers in product(*(range(amount // c + 1) for c in coins))
    )


def test_a_product_by_hand():
    # (2 + 3x)(5 + 7x + x^2) = 10 + 29x + 23x^2 + 3x^3
    assert multiply([2, 3], [5, 7, 1], 3) == [10, 29, 23, 3]


def test_the_result_has_the_length_that_was_asked_for():
    assert multiply([2, 3], [5, 7, 1], 1) == [10, 29]
    assert multiply([2, 3], [5, 7, 1], 6) == [10, 29, 23, 3, 0, 0, 0]
    assert multiply([1, 2, 3, 4], [5, 6, 7, 8], 0) == [5]


def test_powers_of_one_plus_x_count_choices():
    total = [1]
    for _ in range(100):
        total = multiply(total, [1, 1], 100)
    assert total == [comb(100, k) for k in range(101)]


def test_the_order_of_the_factors_plays_no_part():
    a, b = [1, 0, 4, 2], [3, 5]
    assert multiply(a, b, 5) == multiply(b, a, 5) == [3, 5, 12, 26, 10, 0]


def test_ways_counted_by_hand():
    # 5 = 5 = 2+2+1 = 2+1+1+1 = 1+1+1+1+1
    assert ways(5, [1, 2, 5]) == 4 and ways(4, [1, 2, 5]) == 3


def test_agrees_with_trying_everything():
    for coins in ([1, 2, 5], [2, 3], [3, 5, 7], [4]):
        for amount in range(1, 21):
            assert ways(amount, coins) == by_listing(amount, coins), (amount, coins)


def test_nothing_to_pay_and_amounts_that_cannot_be_paid():
    assert ways(0, [1, 2, 5]) == 1 and ways(3, [2]) == 0 and ways(1, [5, 10]) == 0


def test_the_ways_to_pay_two_euros():
    assert ways(200, [200, 100, 50, 20, 10, 5, 2, 1]) == 73_682


def test_the_lists_stay_as_they_were():
    a, b, coins = [1, 2], [3], [2, 1]
    multiply(a, b, 4)
    ways(3, coins)
    assert a == [1, 2] and b == [3] and coins == [2, 1]
