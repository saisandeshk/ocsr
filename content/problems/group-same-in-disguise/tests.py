import random
import time
from itertools import permutations, product

from _load import load_solution

mod = load_solution(__file__)
generators, renaming = mod.generators, mod.renaming


def table(things, op):
    place = {x: i for i, x in enumerate(things)}
    return [[place[op(x, y)] for y in things] for x in things]


def clocks(*sizes):
    """Several clocks side by side."""
    return table(
        list(product(*map(range, sizes))),
        lambda x, y: tuple((a + b) % n for a, b, n in zip(x, y, sizes)),
    )


def twisted(n, m, k):
    """Pairs (a, b) with a of n and b of m hours, where b turns the second a around:
    (a, b) * (c, d) = (a + k**b * c, b + d)."""
    return table(
        list(product(range(n), range(m))),
        lambda x, y: ((x[0] + k ** x[1] * y[0]) % n, (x[1] + y[1]) % m),
    )


def shuffled(s, rng):
    """The same group with other numbers."""
    new = list(range(len(s)))
    rng.shuffle(new)
    out = [[0] * len(s) for _ in s]
    for a, b in product(range(len(s)), repeat=2):
        out[new[a]][new[b]] = new[s[a][b]]
    return out


def works(s, t, f):
    n = range(len(s))
    return sorted(f) == list(n) and all(
        f[s[a][b]] == t[f[a]][f[b]] for a in n for b in n
    )


S4 = table(list(permutations(range(4))), lambda p, q: tuple(p[i] for i in q))


def test_the_generators_of_clocks():
    assert list(generators(clocks(1))) == [] and list(generators(clocks(6))) == [1]
    # The places of (0, 1), (1, 0) in two clocks with 2 and 2 hours are 1 and 2.
    assert list(generators(clocks(2, 2))) == [1, 2]
    assert list(generators(clocks(2, 2, 2, 2))) == [1, 2, 4, 8]


def test_the_generators_are_taken_in_order():
    for s in (S4, twisted(5, 4, 2), clocks(4, 6)):
        chosen = generators(s)
        reached = {next(e for e in range(len(s)) if s[e][e] == e)}
        want = []
        for a in range(len(s)):
            if a not in reached:
                want.append(a)
                reached.add(a)
                while (more := {s[x][y] for x in reached for y in reached}) != reached:
                    reached = more
        assert list(chosen) == want


def test_the_last_element_can_be_a_generator():
    # A clock with two hours: 1 is the last element, and nothing else makes it.
    assert list(generators(clocks(2))) == [1]
    assert list(renaming(clocks(2), clocks(2))) == [0, 1]
    # The same two elements, with the neutral one at the end.
    assert list(renaming([[1, 0], [0, 1]], clocks(2))) == [1, 0]


def test_the_multiplication_modulo_five():
    times = table([1, 2, 3, 4], lambda x, y: x * y % 5)
    assert works(times, clocks(4), renaming(times, clocks(4)))
    assert renaming(times, clocks(2, 2)) is None


def test_a_group_with_new_numbers_is_recognized():
    rng = random.Random(0)
    for s in (
        S4,
        clocks(24),
        clocks(2, 2, 2, 2),
        twisted(12, 2, -1),
        twisted(7, 3, 2),
        clocks(1),
        clocks(2, 12),
    ):
        t = shuffled(s, rng)
        assert works(s, t, renaming(s, t))


def test_clocks_can_be_put_together():
    # A clock with 12 hours shows the remainders by 3 and by 4 at the same time.
    assert works(clocks(12), clocks(3, 4), renaming(clocks(12), clocks(3, 4)))
    assert renaming(clocks(12), clocks(2, 6)) is None


def test_different_sizes_are_different_groups():
    assert renaming(clocks(5), clocks(6)) is None
    assert renaming(clocks(6), clocks(3)) is None


def test_the_orders_alone_do_not_decide():
    first, second = clocks(4, 4), twisted(4, 4, -1)

    def orders(s):
        out = []
        for a in range(len(s)):
            power, k = a, 1
            while s[power][power] != power:
                power, k = s[power][a], k + 1
            out.append(k)
        return sorted(out)

    assert orders(first) == orders(second)
    assert renaming(first, second) is None and renaming(second, first) is None


def test_all_answers_come_in_time():
    start = time.thread_time()
    groups = [
        S4,
        clocks(24),
        clocks(2, 12),
        clocks(2, 2, 6),
        twisted(12, 2, -1),
        twisted(3, 8, -1),
        twisted(12, 2, 5),
        twisted(12, 2, 7),
    ]
    same = [[renaming(s, t) is not None for t in groups] for s in groups]
    assert same == [[i == j for j in range(len(groups))] for i in range(len(groups))]
    assert time.thread_time() - start < 5
