import random
import time

from _load import load_solution

mod = load_solution(__file__)
divide, gcd, two_squares = mod.divide, mod.gcd, mod.two_squares


def times(z, w):
    return z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0]


def norm(z):
    return z[0] ** 2 + z[1] ** 2


def right_division(z, w):
    q, r = divide(z, w)
    product = times(q, w)
    return (
        z == (product[0] + r[0], product[1] + r[1])
        and 2 * norm(r) <= norm(w)
        and all(type(x) is int for x in (*q, *r))
    )


def test_a_division_without_a_remainder():
    assert divide((5, 0), (2, 1)) == ((2, -1), (0, 0))
    assert divide((2, 11), (2, 1)) == ((3, 4), (0, 0))


def test_the_remainder_is_small_for_all_small_numbers():
    near = range(-6, 7)
    for w in [(1, 0), (0, 1), (2, 1), (-3, 2), (0, -4), (3, 3)]:
        for a in near:
            for b in near:
                assert right_division((a, b), w), ((a, b), w)


def test_the_remainder_is_small_for_huge_numbers():
    rng = random.Random(0)
    for _ in range(100):
        a, b, c, d = (rng.randint(-(10**100), 10**100) for _ in range(4))
        assert right_division((a, b), (c, d))
        assert right_division((a, b), (c % 10**40 + 1, d % 10**40))


def test_the_common_divisor_agrees_with_trying_all():
    grid = [(a, b) for a in range(1, 9) for b in range(0, 9)]

    def divides(g, z):
        n = norm(g)
        x, y = times(z, (g[0], -g[1]))
        return x % n == 0 and y % n == 0

    rng = random.Random(1)
    for _ in range(150):
        z, w = [(rng.randint(-5, 5), rng.randint(-5, 5)) for _ in range(2)]
        if (z, w) != ((0, 0), (0, 0)):
            common = [g for g in grid if divides(g, z) and divides(g, w)]
            assert gcd(z, w) == max(common, key=norm), (z, w)


def test_a_common_factor_comes_out_again():
    rng = random.Random(2)
    for _ in range(50):
        g, z, w = [(rng.randint(1, 10**40), rng.randint(0, 10**40)) for _ in range(3)]
        found = gcd(times(g, z), times(g, w))
        assert norm(found) % norm(g) == 0
        assert divide(found, g)[1] == (0, 0)
        assert found[0] > 0 and found[1] >= 0


def test_all_primes_below_two_thousand():
    primes = [
        n for n in range(2, 2000) if all(n % k for k in range(2, int(n**0.5) + 1))
    ]
    for p in primes:
        want = [
            (a, b) for a in range(1, 45) for b in range(a, 45) if a * a + b * b == p
        ]
        assert two_squares(p) == (want[0] if want else None), p


def test_primes_with_many_digits():
    start = time.thread_time()
    for p in (10**30 + 57, 2**89 - 1, 10**60 + 7, 10**60 + 873, 3 * 10**59 + 17):
        found = two_squares(p)
        if p % 4 == 3:
            assert found is None
        else:
            a, b = found
            assert 0 < a <= b and a * a + b * b == p
    assert time.thread_time() - start < 1
