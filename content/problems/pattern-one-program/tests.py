import copy
import math
import random
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
repeat, cheapest = mod.repeat, mod.cheapest


class Counted:
    """An operation that counts how often it is used."""

    def __init__(self, combine):
        self.combine, self.calls = combine, 0

    def __call__(self, a, b):
        self.calls += 1
        return self.combine(a, b)


def by_all_trips(roads, steps):
    """Every trip there is, one by one."""
    m = len(roads)
    best = [[math.inf] * m for _ in range(m)]
    for trip in product(range(m), repeat=steps + 1):
        price = sum(roads[a][b] for a, b in zip(trip, trip[1:]))
        best[trip[0]][trip[-1]] = min(best[trip[0]][trip[-1]], price)
    return best


def test_once_is_the_thing_itself():
    nothing = Counted(lambda a, b: 1 / 0)
    assert repeat(nothing, "x", 1) == "x" and nothing.calls == 0


def test_powers_of_a_whole_number():
    assert [repeat(lambda a, b: a * b, 3, n) for n in range(1, 40)] == [
        3**n for n in range(1, 40)
    ]


def test_texts_and_lists_get_long():
    for n in range(1, 40):
        assert repeat(lambda a, b: a + b, "ab", n) == "ab" * n
        assert repeat(lambda a, b: a + b, [1, 2], n) == [1, 2] * n


def test_no_neutral_element_is_made_up():
    # The largest of some negative numbers: neither 0 nor 1 may get in.
    assert repeat(max, -5, 6) == -5
    assert repeat(lambda a, b: a + b, (7,), 5) == (7,) * 5


def test_few_steps_are_enough():
    for n in [*range(2, 200), 1000, 1023, 1024, 10**18, 2**60 - 1]:
        times = Counted(lambda a, b: (a + b) % 1009)
        assert repeat(times, 1, n) == n % 1009
        assert times.calls <= 2 * math.log2(n), n


def test_a_shuffle_that_is_done_many_times():
    # Permutations: a cycle of 3 and one of 5 are back at the start after 15 rounds.
    x = (1, 2, 0, 4, 5, 6, 7, 3)
    after = lambda a, b: tuple(a[i] for i in b)
    want = tuple(range(8))
    for n in range(1, 31):
        want = after(x, want)
        assert repeat(after, x, n) == want
    assert want == tuple(range(8))


def test_the_cheapest_trips_by_hand():
    roads = [[math.inf, 2, 9], [math.inf, math.inf, 3], [1, math.inf, math.inf]]
    assert cheapest(roads, 1) == roads
    assert cheapest(roads, 2) == [[10, math.inf, 5], [4, math.inf, math.inf],
                                  [math.inf, 3, 10]]


def test_the_cheapest_trips_agree_with_all_trips():
    rng = random.Random(0)
    for _ in range(20):
        roads = [[rng.choice([math.inf, *range(1, 10)]) for _ in range(4)]
                 for _ in range(4)]
        before = copy.deepcopy(roads)
        for steps in (1, 2, 3, 5):
            assert cheapest(roads, steps) == by_all_trips(roads, steps)
        assert roads == before


def test_a_trip_of_a_billion_billion_roads():
    # On a circle of 5 places, only one place can be reached with a given number.
    roads = [[2 if j == (i + 1) % 5 else math.inf for j in range(5)] for i in range(5)]
    steps = 10**18 + 3
    got = cheapest(roads, steps)
    assert all((got[i][j] == 2 * steps) == (j == (i + steps) % 5)
               for i in range(5) for j in range(5))
