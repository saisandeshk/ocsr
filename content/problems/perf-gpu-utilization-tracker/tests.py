import math
import random

from _load import load_solution

mod = load_solution(__file__)
busy, used = mod.busy, mod.used


def test_one_kernel_for_a_part_of_the_time():
    assert busy([(2, 5, 1)], 0, 10) == 0.3 and busy([(0, 10, 1)], 0, 10) == 1


def test_overlaps_count_once():
    assert math.isclose(busy([(0, 4, 1), (3, 6, 1), (8, 9, 1)], 0, 10), 0.7)


def test_a_short_kernel_inside_a_long_one_changes_nothing():
    assert math.isclose(busy([(0, 8, 1), (1, 2, 1), (4, 9, 1)], 0, 10), 0.9)


def test_only_the_part_inside_the_window_counts():
    kernels = [(0, 4, 40.0), (9, 14, 50.0), (20, 30, 7.0)]
    assert math.isclose(busy(kernels, 2, 12), 0.5)
    # 20 operations of the first one and 30 of the second, of 10 * 10 possible ones.
    assert math.isclose(used(kernels, 2, 12, peak=10), 0.5)


def test_operations_of_overlapping_kernels_add_up():
    assert math.isclose(
        used([(0, 2, 6.0), (0, 1, 3.0), (1, 2, 1.0)], 0, 2, peak=10), 0.5
    )


def test_without_kernels_both_are_zero():
    assert busy([], 0, 1) == 0 and used([], 0, 1, 5) == 0


def test_random_kernels_against_a_look_at_every_moment():
    rng = random.Random(0)
    for _ in range(100):
        kernels = []
        for _ in range(rng.randint(1, 8)):
            a = rng.randint(0, 30)
            kernels.append((a, a + rng.randint(1, 12), rng.randint(1, 9)))
        begin = rng.randint(0, 15)
        end = begin + rng.randint(1, 20)
        ticks = [t for t in range(begin, end) if any(a <= t < b for a, b, _ in kernels)]
        assert math.isclose(busy(kernels, begin, end), len(ticks) / (end - begin))
        work = sum(
            o / (b - a) for a, b, o in kernels for t in range(begin, end) if a <= t < b
        )
        assert math.isclose(used(kernels, begin, end, 3), work / (3 * (end - begin)))
