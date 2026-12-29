import math
import time
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
ahead, last_lead = mod.ahead, mod.last_lead

F = Fraction


def test_two_against_two_by_hand():
    assert [bool(ahead(2, 2, n)) for n in range(1, 7)] == [
        False,
        True,
        True,
        True,
        False,
        False,
    ]


def test_a_fraction_as_the_base():
    # 3 / 2 squared is 9 / 4, and more than 2; for 7 / 5 it is less than 2.
    assert not ahead(1, F(3, 2), 2) and ahead(1, F(7, 5), 2)


def test_a_tie_counts_as_ahead():
    for k, n in [(2, 4), (4, 16), (32, 256)]:
        assert n**k == 2**n
        assert ahead(k, 2, n) and last_lead(k, 2) == n
    assert 27**9 == 3**27
    assert ahead(9, 3, 27) and last_lead(9, 3) == 27


def test_powers_that_are_never_ahead():
    for k, b in [(1, 2), (1, 3), (1, F(3, 2)), (2, 3), (5, 10)]:
        want = max([n for n in range(1, 200) if n**k >= F(b) ** n], default=0)
        assert last_lead(k, b) == want, (k, b)


def test_small_cases_by_trying_all():
    for k in range(1, 8):
        for b in (F(5, 4), F(4, 3), F(7, 5), 2, F(5, 2), 3, 7, 50):
            want = max([n for n in range(1, 200) if n**k >= F(b) ** n], default=0)
            assert last_lead(k, b) == want, (k, b)


def test_the_answer_is_the_last_one_by_logarithms():
    for k, b in [(100, 2), (57, F(11, 10)), (200, F(21, 20)), (3, F(101, 100))]:
        n = last_lead(k, b)
        gap = [k * math.log(m) - m * math.log(b) for m in (n, n + 1, 2 * n)]
        assert gap[0] > 0 > gap[1] > gap[2], (k, b)


def test_the_contest_of_the_statement_in_time():
    start = time.thread_time()
    assert last_lead(100, F(101, 100)) == 117308
    n = last_lead(200, F(101, 100))
    assert time.thread_time() - start < 2
    assert 200 * math.log(n) > n * math.log(1.01)
    assert 200 * math.log(n + 1) < (n + 1) * math.log(1.01)


def test_the_result_is_a_whole_number():
    assert type(last_lead(5, 2)) is int
