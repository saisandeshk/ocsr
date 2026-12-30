import cmath
import math
import time

from _load import load_solution

mod = load_solution(__file__)
seed, closest, arms = mod.seed, mod.closest, mod.arms

GOLDEN = (3 - math.sqrt(5)) / 2


def near(p, q):
    return math.dist(p, q) < 1e-9


def test_the_first_seeds_with_a_quarter_turn():
    assert near(seed(1, 0.25), (0, 1))
    assert near(seed(2, 0.25), (-math.sqrt(2), 0))
    assert near(seed(3, 0.25), (0, -math.sqrt(3)))
    assert near(seed(4, 0.25), (2, 0))


def test_a_seed_is_the_older_one_turned_and_moved_out():
    step = cmath.exp(2j * math.pi * GOLDEN)
    for k in range(1, 300):
        z = complex(*seed(k, GOLDEN)) * step * math.sqrt((k + 1) / k)
        assert near(seed(k + 1, GOLDEN), (z.real, z.imag))


def test_the_closest_two_in_straight_rows():
    # With half a turn there are two rows, with 1 and 3 in one, 2 and 4 in the other.
    assert math.isclose(closest(3, 0.5), math.sqrt(3) - 1, abs_tol=1e-9)
    assert math.isclose(closest(4, 0.5), 2 - math.sqrt(2), abs_tol=1e-9)
    # In one row the last two are the closest.
    assert math.isclose(closest(100, 0), 10 - math.sqrt(99), abs_tol=1e-9)


def test_the_closest_two_by_a_grid():
    # The law of cosines gives the same distance without any coordinates.
    for turn in (0.3, 0.2222, GOLDEN, 1 / math.pi):
        want = min(math.sqrt(max(0, j + k - 2 * math.sqrt(j * k)
                                 * math.cos(2 * math.pi * turn * (k - j))))
                   for k in range(2, 121) for j in range(1, k))
        assert abs(closest(120, turn) - want) < 1e-6


def test_the_golden_angle_keeps_the_seeds_apart():
    assert closest(600, GOLDEN) > 1.6
    assert all(closest(200, i / 60) < 1.6 for i in range(1, 31))


def test_the_arms_are_fibonacci_numbers():
    fibonacci = [1, 1]
    while fibonacci[-1] < 1000:
        fibonacci.append(fibonacci[-1] + fibonacci[-2])
    pairs = list(zip(fibonacci, fibonacci[1:]))
    for k in (20, 50, 100, 200, 500, 1000, 2000):
        assert tuple(arms(k, GOLDEN)) in pairs, k


def test_in_a_straight_row_the_last_two_are_the_neighbors():
    assert tuple(arms(10, 0.0)) == (1, 2)
    # There are only two older seeds, and the center is none.
    assert tuple(arms(3, 0.5)) == (1, 2)


def test_other_turns_have_other_arms():
    assert tuple(arms(500, 1 / math.pi)) == (22, 44)
    assert tuple(arms(20, math.sqrt(2) - 1)) == (5, 12)
    assert tuple(arms(200, math.sqrt(2) - 1)) == (29, 41)


def test_six_hundred_seeds_are_compared_in_time():
    start = time.thread_time()
    closest(600, GOLDEN)
    assert time.thread_time() - start < 2
