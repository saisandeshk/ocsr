import random
import time
from collections import Counter

from _load import load_solution

mod = load_solution(__file__)
stroke, all_codes = mod.stroke, mod.all_codes


def draws(way, lines):
    """Whether the way uses each line exactly once."""
    used = Counter(frozenset(pair) for pair in zip(way, way[1:]))
    return used == Counter(frozenset(line) for line in lines)


def can_be_drawn(lines):
    """Tries everything."""

    def go(corner, left):
        return not left or any(
            go(b if a == corner else a, left[:i] + left[i + 1 :])
            for i, (a, b) in enumerate(left)
            if corner in (a, b)
        )

    return any(
        go(corner, list(lines)) for corner in {c for line in lines for c in line}
    )


def test_the_house_starts_at_the_bottom():
    house = [(1, 2), (2, 3), (3, 4), (4, 1), (1, 3), (2, 4), (3, 5), (4, 5)]
    way = stroke(house)
    assert draws(way, house) and {way[0], way[-1]} == {1, 2}


def test_the_bridges_of_koenigsberg():
    bridges = [
        ("A", "B"),
        ("A", "B"),
        ("A", "C"),
        ("A", "C"),
        ("A", "D"),
        ("B", "D"),
        ("C", "D"),
    ]
    assert stroke(bridges) is None
    # With one more bridge a walk is possible, and with two a round trip.
    more = bridges + [("B", "C")]
    assert draws(stroke(more), more)
    way = stroke(more + [("A", "D")])
    assert way[0] == way[-1] and len(way) == 10


def test_two_figures_apart_need_two_strokes():
    assert stroke([(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]) is None
    assert stroke([(0, 1), (2, 3)]) is None
    assert draws(stroke([(7, 3)]), [(7, 3)])


def test_small_figures_by_trying_everything():
    rng = random.Random(0)
    seen = Counter()
    for _ in range(300):
        n = rng.randint(2, 5)
        lines = [tuple(rng.sample(range(n), 2)) for _ in range(rng.randint(1, 7))]
        way, possible = stroke(lines), can_be_drawn(lines)
        assert (way is not None) == possible, lines
        assert way is None or draws(way, lines), lines
        seen[possible] += 1
    assert min(seen.values()) > 20


def test_the_codes_of_a_lock():
    for symbols, n in (("01", 1), ("01", 3), ("01", 8), ("abc", 4), ("0123456789", 3)):
        text = all_codes(symbols, n)
        codes = {text[i : i + n] for i in range(len(text) - n + 1)}
        assert len(text) == len(symbols) ** n + n - 1, (symbols, n)
        assert len(codes) == len(symbols) ** n and set(text) == set(symbols)


def test_a_long_stroke_in_time():
    rng = random.Random(1)
    corners = [rng.randrange(5000) for _ in range(100_001)]
    lines = [(a, b) for a, b in zip(corners, corners[1:]) if a != b]
    # Taking out equal neighbors keeps it a single walk.
    rng.shuffle(lines)
    start = time.thread_time()
    way = stroke(lines)
    assert time.thread_time() - start < 2
    assert draws(way, lines)
