import random
from collections import Counter
from itertools import combinations, product

from _load import load_solution

mod = load_solution(__file__)
shares, through, alibi = mod.shares, mod.through, mod.alibi

LARGE = 2**127 - 1


def value(coefficients, x, p):
    return sum(c * pow(x, i, p) for i, c in enumerate(coefficients)) % p


def test_the_shares_are_values_of_the_polynomial():
    rng = random.Random(0)
    for p in (7, 1613, LARGE):
        for k in (1, 2, 5):
            f = [rng.randrange(p) for _ in range(k)]
            want = [(x, value(f, x, p)) for x in range(1, 7)]
            assert [tuple(point) for point in shares(f[0], f[1:], 6, p)] == want


def test_any_three_of_five_open_the_safe():
    rng = random.Random(1)
    f = [rng.randrange(LARGE) for _ in range(3)]
    points = [(x, value(f, x, LARGE)) for x in range(1, 6)]
    for some in combinations(points, 3):
        some = list(some)
        rng.shuffle(some)
        assert list(through(some, LARGE)) == f


def test_the_only_polynomial_by_trying_all():
    p = 5
    fits = {}
    for f in product(range(p), repeat=3):
        fits.setdefault(tuple(value(f, x, p) for x in (0, 2, 3)), []).append(list(f))
    assert len(fits) == p**3
    for (a, b, c), found in fits.items():
        assert [list(through([(2, b), (0, a), (3, c)], p))] == found


def test_more_points_than_the_degree_needs():
    points = [(x, (3 * x + 5) % 101) for x in (4, 9, 50, 77)]
    assert list(through(points, 101)) == [5, 3, 0, 0]
    assert list(through([(8, 6)], 11)) == [6]


def test_twenty_points_with_large_numbers():
    rng = random.Random(2)
    points = [
        (x, rng.randrange(LARGE)) for x in {rng.randrange(LARGE) for _ in range(20)}
    ]
    f = through(points, LARGE)
    assert len(f) == 20 and all(type(c) is int and 0 <= c < LARGE for c in f)
    assert all(value(f, x, LARGE) == y for x, y in points)


def test_every_secret_has_an_alibi():
    p = 11
    points = [(2, 7), (5, 0)]
    for secret in range(p):
        coins = list(alibi(points, secret, p))
        assert len(coins) == 2 and all(0 <= c < p for c in coins)
        assert all(value([secret, *coins], x, p) == y for x, y in points)
    assert list(alibi([], 5, 11)) == []


def test_what_two_people_see_is_the_same_for_all_secrets():
    # All coins are thrown once. For each secret, each pair of numbers appears once.
    p = 5
    for secret in range(p):
        seen = Counter(
            tuple(y for _, y in shares(secret, list(coins), 4, p)[1:3])
            for coins in product(range(p), repeat=2)
        )
        assert len(seen) == p**2 and set(seen.values()) == {1}
