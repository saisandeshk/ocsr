import math
from itertools import permutations, product

from _load import load_solution

mod = load_solution(__file__)
cube, paintings, necklaces = mod.cube, mod.paintings, mod.necklaces

# The directions in which the six faces look.
FACES = [(0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)]


def turns_in_space():
    """All permutations of the faces that are rotations: they keep opposite faces
    opposite, and right-handed corners right-handed."""

    def volume(a, b, c):
        return sum(
            a[i] * (b[(i + 1) % 3] * c[(i + 2) % 3] - b[(i + 2) % 3] * c[(i + 1) % 3])
            for i in range(3)
        )

    out = set()
    for g in permutations(range(6)):
        opposite = all(
            FACES[g[i]] == tuple(-x for x in FACES[g[i + 1]]) for i in (0, 2, 4)
        )
        if opposite and (
            volume(*(FACES[g[i]] for i in (0, 2, 4)))
            == volume(*(FACES[i] for i in (0, 2, 4)))
        ):
            out.add(g)
    return out


def classes(group, places, colors):
    """Goes through all paintings and puts the equal ones together."""
    seen, count = set(), 0
    for x in product(range(colors), repeat=places):
        if x not in seen:
            count += 1
            seen |= {tuple(x[i] for i in g) for g in group}
    return count


def test_the_turns_of_a_cube_are_rotations():
    turns = [tuple(g) for g in cube()]
    assert len(turns) == 24 and set(turns) == turns_in_space()


def test_cubes_with_few_colors_by_going_through_all():
    group = turns_in_space()
    for k in (1, 2, 3, 4):
        assert paintings(list(group), k) == classes(group, 6, k), k


def test_cubes_with_many_colors():
    group = list(turns_in_space())
    for k in (7, 100, 10**9):
        assert 24 * paintings(group, k) == k**6 + 3 * k**4 + 12 * k**3 + 8 * k**2
    assert type(paintings(group, 5)) is int


def test_without_symmetry_every_painting_counts():
    assert paintings([(0, 1, 2, 3, 4)], 3) == 3**5


def test_other_groups_than_the_cube():
    square = [(0, 1, 2, 3), (1, 2, 3, 0), (2, 3, 0, 1), (3, 0, 1, 2)]
    assert paintings(square, 2) == classes(square, 4, 2) == 6
    rows = [(0, 1, 2), (2, 1, 0)]
    assert paintings(rows, 10) == 550
    # With all permutations of the places, only the number of each color counts.
    assert paintings(list(permutations(range(5))), 3) == math.comb(7, 2)


def test_short_necklaces_by_going_through_all():
    for n in range(1, 9):
        ring = {
            tuple((s * i + r) % n for i in range(n)) for r in range(n) for s in (1, -1)
        }
        for k in (1, 2, 3):
            assert necklaces(n, k) == classes(ring, n, k), (n, k)


def test_a_necklace_with_a_prime_number_of_beads():
    # Then a turn has a single cycle, and turning over leaves one bead in its place.
    for p in (3, 7, 101, 199):
        want = (2**p + (p - 1) * 2 + p * 2 ** ((p + 1) // 2)) // (2 * p)
        assert necklaces(p, 2) == want
