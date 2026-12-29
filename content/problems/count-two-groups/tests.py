import random
import time
from collections import Counter
from itertools import combinations

from _load import load_solution

mod = load_solution(__file__)
same_hands, block, two_groups = mod.same_hands, mod.block, mod.two_groups


def check_hands(people, handshakes):
    a, b = same_hands(people, handshakes)
    count = [sum(p in pair for pair in handshakes) for p in (a, b)]
    assert a != b and {a, b} <= set(range(people)) and count[0] == count[1]


def check_block(numbers):
    i, j = block(numbers)
    assert 0 <= i < j <= len(numbers) and sum(numbers[i:j]) % len(numbers) == 0


def check_groups(numbers):
    left, right = two_groups(numbers)
    assert left and right and sum(left) == sum(right)
    assert not Counter(left) + Counter(right) - Counter(numbers), (numbers, left, right)


def test_every_party_with_five_people():
    pairs = list(combinations(range(5), 2))
    for bits in range(2 ** len(pairs)):
        check_hands(5, [pair for k, pair in enumerate(pairs) if bits >> k & 1])


def test_the_smallest_and_a_large_party():
    check_hands(2, [])
    check_hands(2, [(1, 0)])
    # Nearly all numbers of hands occur here: person k shakes hands with all
    # from 99 - k on.
    check_hands(100, [(a, b) for a, b in combinations(range(100), 2) if a + b >= 99])


def test_blocks_in_all_short_lists():
    rng = random.Random(0)
    for _ in range(500):
        n = rng.randint(1, 12)
        check_block([rng.randint(-20, 20) for _ in range(n)])
    # Here only the whole list works.
    assert tuple(block([1] * 9)) == (0, 9)


def test_a_long_list_of_numbers():
    numbers = [1] * 100_000
    start = time.thread_time()
    assert tuple(block(numbers)) == (0, 100_000)
    assert time.thread_time() - start < 1


def test_ten_numbers_below_a_hundred():
    rng = random.Random(1)
    for _ in range(300):
        check_groups(rng.sample(range(1, 100), 10))


def test_equal_numbers_and_hard_lists():
    check_groups([2, 2, 1])
    check_groups([1, 1])
    check_groups([1, 2, 3])
    # The powers of two reach every sum only once. The last number decides.
    for last in (1, 777, 2**14 - 1):
        check_groups([2**k for k in range(14)] + [last])


def test_thirty_large_numbers_in_time():
    rng = random.Random(2)
    for _ in range(3):
        numbers = [rng.randrange(1, 10**7) for _ in range(30)]
        start = time.thread_time()
        check_groups(numbers)
        assert time.thread_time() - start < 1
