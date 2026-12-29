import time
from fractions import Fraction
from math import floor, gcd

from _load import load_solution

mod = load_solution(__file__)
fraction, number = mod.fraction, mod.number


def test_the_first_rows_by_hand():
    want = "1 1/2 2 1/3 3/2 2/3 3 1/4 4/3 3/5 5/2 2/5 5/3 3/4 4"
    assert [fraction(n) for n in range(1, 16)] == [Fraction(x) for x in want.split()]


def test_numbers_of_some_fractions():
    assert [number(Fraction(x)) for x in ("1", "1/2", "2/3", "3/4", "5/2")] == [
        1, 2, 6, 14, 11]
    assert number(4) == 15


def test_every_result_is_a_fraction_or_a_whole_number():
    assert type(fraction(1)) is Fraction and type(fraction(6)) is Fraction
    assert type(number(Fraction(7, 3))) is int


def test_there_and_back_for_many_numbers():
    for n in [*range(1, 5000), 10**50 + 1, 2**200 - 1, 2**200, 3**100]:
        assert number(fraction(n)) == n


def test_every_small_fraction_has_a_number_of_its_own():
    fractions = {Fraction(a, b) for a in range(1, 40) for b in range(1, 40)}
    numbers = {number(q) for q in fractions}
    assert len(numbers) == len(fractions)
    assert all(fraction(number(q)) == q for q in fractions)


def test_the_order_follows_the_formula_for_the_next_one():
    q = Fraction(1)
    for n in range(1, 3000):
        assert fraction(n) == q
        q = 1 / (2 * floor(q) - q + 1)


def test_each_fraction_is_in_lowest_terms_by_itself():
    for n in range(1, 500):
        q = fraction(n)
        assert gcd(q.numerator, q.denominator) == 1
        # The bottom of each one is the top of the next.
        assert q.denominator == fraction(n + 1).numerator


def test_a_number_with_a_thousand_digits():
    start = time.thread_time()
    n = 2**1000 + 2**500 + 12345
    assert number(fraction(n)) == n
    assert fraction(2**3000) == Fraction(1, 3001)
    assert time.thread_time() - start < 1


def test_a_large_whole_number_lies_far_down():
    start = time.thread_time()
    assert number(Fraction(100_000)) == 2**100_000 - 1
    assert number(Fraction(1, 100_000)) == 2**99_999
    assert time.thread_time() - start < 1
