import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
add_fits, multiply_fits, read_int = mod.add_fits, mod.multiply_fits, mod.read_int
Int, Undefined = mod.Int, mod.Undefined

LOW, HIGH = -(2**31), 2**31 - 1
EDGES = [LOW, LOW + 1, -65536, -46341, -46340, -2, -1, 0, 1, 2, 3, 46340, 46341]
EDGES += [65535, 65536, 2**30 - 1, 2**30, -(2**30), HIGH - 1, HIGH, LOW // 3, HIGH // 3]


def fits(value):
    """The truth, from Python's numbers without a limit."""
    return LOW <= value <= HIGH


def pairs(seed):
    """All pairs of the edges, and random ones of every size."""
    rng = random.Random(seed)
    out = [(a, b) for a in EDGES for b in EDGES]
    for _ in range(2000):
        a, b = (rng.randint(0, 2 ** rng.randint(1, 31) - 1) for _ in range(2))
        out.append((rng.choice([a, -a]), rng.choice([b, -b])))
    return out


def test_the_class_computes_as_c_does():
    assert Int(-7) / Int(2) == -3 and Int(HIGH) - 1 == HIGH - 1
    for wrong in (lambda: Int(HIGH) + 1, lambda: Int(LOW) / -1, lambda: -Int(LOW)):
        with pytest.raises(Undefined):
            wrong()


def test_sums_next_to_the_two_limits():
    assert add_fits(Int(HIGH), Int(0)) and not add_fits(Int(HIGH), Int(1))
    assert add_fits(Int(LOW), Int(0)) and not add_fits(Int(LOW), Int(-1))
    assert add_fits(Int(LOW), Int(HIGH)) and not add_fits(Int(LOW), Int(LOW))


def test_sums_of_all_sizes_and_signs():
    for a, b in pairs(0):
        assert add_fits(Int(a), Int(b)) == fits(a + b), (a, b)


def test_products_next_to_the_limits():
    assert not multiply_fits(Int(65536), Int(32768))
    assert multiply_fits(Int(65536), Int(-32768))
    assert multiply_fits(Int(-32768), Int(65536))
    assert multiply_fits(Int(46340), Int(-46340))
    assert not multiply_fits(Int(46341), Int(46341))


def test_the_smallest_number_times_minus_one():
    assert not multiply_fits(Int(LOW), Int(-1))
    assert not multiply_fits(Int(-1), Int(LOW))
    assert multiply_fits(Int(LOW), Int(1)) and multiply_fits(Int(1), Int(LOW))
    assert multiply_fits(Int(LOW), Int(0)) and multiply_fits(Int(0), Int(LOW))


def test_products_of_all_sizes_and_signs():
    for a, b in pairs(1):
        assert multiply_fits(Int(a), Int(b)) == fits(a * b), (a, b)


def test_small_numbers_are_read():
    texts = ["0", "7", "-0", "-120", "0042", "0000000000001"]
    assert [read_int(t) for t in texts] == [0, 7, 0, -120, 42, 1]
    assert isinstance(read_int("12"), Int)


def test_the_two_limits_can_be_read_and_nothing_beyond():
    assert read_int(str(HIGH)) == HIGH and read_int(str(LOW)) == LOW
    beyond = [HIGH + 1, LOW - 1, HIGH + 3, 2**32, -(2**32), 10**10, 2**64 + 5]
    assert [read_int(str(n)) for n in beyond] == [None] * len(beyond)


def test_random_texts_around_the_limits():
    rng = random.Random(2)
    for _ in range(2000):
        n = rng.choice([LOW, HIGH, 0]) + rng.randint(-1000, 1000) * rng.choice(
            [1, 9**7]
        )
        assert read_int(str(n)) == (n if fits(n) else None), n
