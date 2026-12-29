import math
import random
import time
from itertools import permutations

from _load import load_solution

mod = load_solution(__file__)
then, order, group, cosets = mod.then, mod.order, mod.group, mod.cosets


def deal(p, cards):
    return [cards[i] for i in p]


def perfect(n):
    """The deck, really cut into halves and put together again."""
    cards = list(range(n))
    out = []
    for left, right in zip(cards[: n // 2], cards[n // 2 :]):
        out += [left, right]
    return tuple(out)


def cycles(*lengths):
    """A shuffle that moves the cards in circles of these lengths."""
    p, start = [], 0
    for k in lengths:
        p += [start + (i + 1) % k for i in range(k)]
        start += k
    return tuple(p)


def test_first_one_shuffle_then_the_other():
    rng = random.Random(0)
    for n in (2, 5, 11):
        p, q = [tuple(rng.sample(range(n), n)) for _ in "pq"]
        cards = [chr(97 + i) for i in range(n)]
        assert deal(then(p, q), cards) == deal(q, deal(p, cards))
    assert tuple(then((1, 2, 0), (1, 0, 2))) == (2, 1, 0)


def test_the_order_by_really_shuffling():
    rng = random.Random(1)
    for _ in range(50):
        n = rng.randint(1, 9)
        p = tuple(rng.sample(range(n), n))
        cards, count = deal(p, range(n)), 1
        while cards != list(range(n)):
            cards, count = deal(p, cards), count + 1
        assert order(p) == count


def test_perfect_shuffles_of_large_decks():
    assert order(perfect(52)) == 8 and order(perfect(54)) == 52
    for n in (2, 8, 64, 100, 1000):
        k = 1
        while pow(2, k, n - 1) != 1 % (n - 1):
            k += 1
        assert order(perfect(n)) == k, n


def test_an_order_of_two_hundred_million():
    start = time.thread_time()
    primes = (2, 3, 5, 7, 11, 13, 17, 19, 23)
    assert order(cycles(*primes)) == math.prod(primes) == 223092870
    assert order(cycles(4, 6, 1)) == 12 and order((0, 1, 2)) == 1
    assert time.thread_time() - start < 0.5


def test_all_orders_of_a_few_cards():
    for n in (1, 3, 4, 5):
        swap, turn = tuple([1, 0, *range(2, n)][:n]), tuple([*range(1, n), 0])
        assert group([swap if n > 1 else (0,), turn]) == set(permutations(range(n)))


def test_a_group_from_one_shuffle():
    found = group([cycles(4, 6)])
    assert len(found) == 12 and tuple(range(10)) in found
    assert all(then(p, q) in found for p in found for q in found)


def test_the_group_is_cut_into_equal_pieces():
    whole = group([(1, 0, 2, 3), (1, 2, 3, 0)])
    for p in ((1, 0, 2, 3), (1, 2, 0, 3), (1, 2, 3, 0), (1, 0, 3, 2), (0, 1, 2, 3)):
        part = group([p])
        pieces = cosets(whole, part)
        assert all(len(c) == len(part) for c in pieces)
        assert len(pieces) * len(part) == len(whole) == 24
        assert set().union(*pieces) == whole


def test_which_shuffles_lie_together():
    # Two shuffles belong together if one is the other after a shuffle of the part.
    whole, part = group([(1, 0, 2), (1, 2, 0)]), {(0, 1, 2), (1, 0, 2)}
    want = {frozenset(q for q in whole if any(deal(g, deal(h, "abc")) == deal(q, "abc")
                                              for h in part)) for g in whole}
    assert set(map(frozenset, cosets(whole, part))) == want and len(want) == 3


def test_every_order_divides_the_size():
    whole = group([perfect(8), (4, 0, 5, 1, 6, 2, 7, 3)])
    assert len(whole) == 24 and all(24 % order(p) == 0 for p in whole)
