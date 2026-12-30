import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
magic, divide, divisor = mod.magic, mod.divide, mod.divisor


def right_for_all(d, m, s, limit):
    return all(x * m >> s == x // d for x in range(limit + 1))


def test_a_power_of_two_needs_only_a_shift():
    assert [magic(d, 1000) for d in (1, 2, 8, 64)] == [(1, 0), (1, 1), (1, 3), (1, 6)]


def test_numbers_up_to_99_divided_by_3():
    m, s = magic(3, 99)
    assert m == -(-(2**s) // 3) and right_for_all(3, m, s, 99)
    # No smaller shift is enough.
    assert not any(right_for_all(3, -(-(2**t) // 3), t, 99) for t in range(s))


@pytest.mark.parametrize("limit", [40, 127, 255, 1000])
def test_small_cases_against_trying_everything(limit):
    for d in range(1, 41):
        m, s = magic(d, limit)
        assert m == -(-(2**s) // d) and right_for_all(d, m, s, limit)
        t = s - 1
        assert s == 0 or not right_for_all(d, -(-(2**t) // d), t, limit)
        assert not any(right_for_all(d, -(-(2**t) // d), t, limit) for t in range(s))


def test_a_limit_right_below_a_multiple():
    # The limit itself is the most dangerous number here.
    for d, limit in ((3, 8), (6, 11), (7, 27), (15, 29)):
        m, s = magic(d, limit)
        assert right_for_all(d, m, s, limit)
        assert not any(right_for_all(d, -(-(2**t) // d), t, limit) for t in range(s))


def test_the_constants_that_gcc_writes():
    # From the listings of x / 7, x / 10, x / 100 and x / 1000 for an int.
    want = {7: (0x92492493, 34), 10: (0x66666667, 34)}
    want |= {100: (0x51EB851F, 37), 1000: (0x10624DD3, 38)}
    assert {d: magic(d, 2**31 - 1) for d in want} == want


def test_seven_needs_one_bit_more_than_there_are():
    m, s = magic(7, 2**32 - 1)
    assert (m, s) == (0x124924925, 35) and m.bit_length() == 33
    assert magic(7, 2**31 - 1)[0].bit_length() == 32


def test_64_bits_at_the_dangerous_places():
    rng = random.Random(0)
    limit = 2**64 - 1
    large = [rng.randrange(1, 2**63) for _ in range(20)]
    for d in [3, 5, 6, 7, 10, 641, 10**9 + 7, *large]:
        m, s = magic(d, limit)
        assert s <= 64 + d.bit_length()
        for _ in range(100):
            q = rng.randint(1, limit // d)
            assert (q * d * m >> s, (q * d - 1) * m >> s) == (q, q - 1)
        assert limit * m >> s == limit // d


def test_negative_numbers_are_cut_off_toward_zero():
    for d in (2, 3, 7, 10):
        m, s = magic(d, 500)
        for x in range(-500, 501):
            size = abs(x) // d
            assert divide(x, m, s) == (size if x >= 0 else -size)


def test_the_divisor_is_found_again():
    for limit in (2**31, 2**64):
        for d in [*range(1, 300), 1000, 86400, 10**9]:
            assert divisor(*magic(d, limit)) == d
    assert all(divisor(*magic(d, d)) == d for d in range(1, 200))
