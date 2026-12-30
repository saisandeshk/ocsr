import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
geohash, around, nearby, distance = mod.geohash, mod.around, mod.nearby, mod.distance


def by_halving(lat, lon, length):
    """The description, word by word."""
    west, east, south, north = -180.0, 180.0, -90.0, 90.0
    bits = ""
    for i in range(5 * length):
        if i % 2 == 0:
            middle = (west + east) / 2
            bits += "1" if lon >= middle else "0"
            west, east = (middle, east) if lon >= middle else (west, middle)
        else:
            middle = (south + north) / 2
            bits += "1" if lat >= middle else "0"
            south, north = (middle, north) if lat >= middle else (south, middle)
    return "".join(mod.LETTERS[int(bits[i : i + 5], 2)] for i in range(0, len(bits), 5))


def test_well_known_places():
    assert geohash(42.6, -5.6, 5) == "ezs42"
    assert geohash(57.64911, 10.40744, 11) == "u4pruydqqvj"
    assert geohash(48.8584, 2.2945, 5) == "u09tu"


def test_the_edges_of_the_world():
    assert geohash(0, 0, 3) == "s00"
    assert geohash(-90, -180, 4) == "0000" and geohash(90, 180, 4) == "zzzz"


def test_random_places_against_the_description():
    rng = random.Random(1)
    for _ in range(400):
        lat, lon, length = (
            rng.uniform(-90, 90),
            rng.uniform(-180, 180),
            rng.randint(1, 9),
        )
        code = geohash(lat, lon, length)
        assert code == by_halving(lat, lon, length)
        assert geohash(lat, lon, length + 1).startswith(code)


def test_the_neighbors_of_a_cell_with_an_odd_and_an_even_length():
    assert around("ezs42") == {
        "ezefr",
        "ezs48",
        "ezs49",
        "ezefx",
        "ezs42",
        "ezs43",
        "ezefp",
        "ezs40",
        "ezs41",
    }
    assert around("s0") == {"ec", "s1", "s3", "eb", "s0", "s2", "7z", "kp", "kr"}


def test_the_world_goes_on_in_the_east_and_ends_in_the_north():
    east = geohash(10, 179.99, 4)
    assert geohash(10, -179.99, 4) in around(east) and len(around(east)) == 9
    assert len(around("zzzz")) == 6 and len(around("0")) == 6
    assert geohash(89.9, -179.9, 4) in around("zzzz")


def test_neighbors_are_a_step_away():
    rng = random.Random(2)
    for _ in range(200):
        length = rng.randint(2, 6)
        wide, high = 360 / 2 ** ((5 * length + 1) // 2), 180 / 2 ** (5 * length // 2)
        lat, lon = rng.uniform(-80, 80), rng.uniform(-170, 170)
        if 2 * high > 9 or 2 * wide > 9:
            continue
        steps = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        want = {geohash(lat + dy * high, lon + dx * wide, length) for dy, dx in steps}
        assert around(geohash(lat, lon, length)) == want


def test_the_search_against_all_places():
    rng = random.Random(3)
    for lat, lon in ((0, 0), (51.5, 0), (-33.9, 151.2), (5, 180), (45, -90)):
        places = []
        for i in range(400):
            east = (lon + rng.uniform(-0.04, 0.04) + 180) % 360 - 180
            places.append((f"p{i}", lat + rng.uniform(-0.03, 0.03), east))
        index = {}
        for place in places:
            index.setdefault(geohash(place[1], place[2], 6), []).append(place)
        size = len(index)
        for km in (0.1, 0.6):
            for _ in range(5):
                a, b = lat + rng.uniform(-0.02, 0.02), lon + rng.uniform(-0.03, 0.0)
                want = sorted(
                    (distance(a, b, la, lo), name)
                    for name, la, lo in places
                    if distance(a, b, la, lo) <= km
                )
                assert nearby(index, a, b, km) == want
        assert len(index) == size


def test_only_nearby_cells_are_looked_at():
    index = {"s00000": [("here", 0.001, 0.001)], "u09tun": None}
    found = nearby(index, 0.0, 0.0, 0.5)
    assert [name for _, name in found] == ["here"]
    assert found[0][0] == pytest.approx(0.157, abs=0.001)
    # A place that is exactly as far away as allowed is one of them.
    assert nearby(index, 0.0, 0.0, found[0][0]) == found
    assert nearby({}, 1, 2, 3) == []
