import math
import random
from itertools import permutations

from _load import load_solution

mod = load_solution(__file__)
table_of, flaw, orders = mod.table_of, mod.flaw, mod.orders

TRAP = [
    [0, 1, 2, 3, 4],
    [1, 0, 3, 4, 2],
    [2, 4, 0, 1, 3],
    [3, 2, 4, 0, 1],
    [4, 3, 1, 2, 0],
]


def clock(n):
    return [[(a + b) % n for b in range(n)] for a in range(n)]


def is_true(table, report):
    """Checks a reported flaw by looking it up."""
    n = range(len(table))
    neutral = [e for e in n if all(table[e][a] == a and table[a][e] == a for a in n)]
    if report[0] == "neutral":
        return not neutral
    if report[0] == "inverse":
        e, a = neutral[0], report[1]
        return all(table[a][b] != e or table[b][a] != e for b in n)
    _, a, b, c = report
    return table[table[a][b]][c] != table[a][table[b][c]]


def test_the_table_of_a_clock():
    assert [list(row) for row in table_of(range(5), lambda x, y: (x + y) % 5)] == clock(
        5
    )


def test_the_table_of_other_things():
    words = ["", "a", "b"]
    table = table_of(words, lambda x, y: x if not y else y)
    assert [list(row) for row in table] == [[0, 1, 2], [1, 1, 2], [2, 1, 2]]


def test_clocks_and_permutations_are_groups():
    for n in (1, 2, 7, 12, 60):
        assert flaw(clock(n)) is None
    shuffles = list(permutations(range(4)))
    table = table_of(shuffles, lambda p, q: tuple(p[i] for i in q))
    assert flaw(table) is None


def test_multiplication_modulo_a_prime():
    for m in range(2, 14):
        products = [(x * y) % m for x in range(1, m) for y in range(1, m)]
        if 0 not in products:
            assert flaw(table_of(range(1, m), lambda x, y: x * y % m)) is None
            assert all(m % k for k in range(2, m))


def test_subtraction_has_no_neutral_element():
    table = [[(a - b) % 6 for b in range(6)] for a in range(6)]
    report = flaw(table)
    assert report[0] == "neutral" or is_true(table, report)
    assert flaw([[1, 1], [1, 1]]) is not None


def test_a_missing_inverse_is_named():
    # The larger of two numbers: 0 is neutral, and nothing else can be undone.
    table = [[max(a, b) for b in range(5)] for a in range(5)]
    report = flaw(table)
    assert report[0] == "inverse" and report[1] in (1, 2, 3, 4)
    # Multiplication of 0 and 1: 1 is neutral, and nothing undoes a 0.
    assert flaw([[0, 0], [0, 1]]) == ("inverse", 0)


def test_the_trap_is_not_associative():
    report = flaw(TRAP)
    assert report[0] == "associative" and len(report) == 4 and is_true(TRAP, report)


def test_a_single_wrong_entry_is_found():
    rng = random.Random(0)
    for _ in range(60):
        n = rng.randint(3, 9)
        table = clock(n)
        a, b = rng.randrange(n), rng.randrange(n)
        table[a][b] = (table[a][b] + rng.randint(1, n - 1)) % n
        report = flaw(table)
        assert report is not None and is_true(table, report)


def test_the_orders_on_a_clock():
    for n in (1, 6, 12, 35):
        assert list(orders(clock(n))) == [n // math.gcd(n, a) for a in range(n)]


def test_the_orders_of_three_cards():
    shuffles = list(permutations(range(3)))
    rng = random.Random(1)
    rng.shuffle(shuffles)
    found = orders(table_of(shuffles, lambda p, q: tuple(p[i] for i in q)))
    for p, order in zip(shuffles, found):
        fixed = sum(i == x for i, x in enumerate(p))
        assert order == {3: 1, 1: 2, 0: 3}[fixed]
