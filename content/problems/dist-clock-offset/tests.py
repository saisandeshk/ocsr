import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
offset, best, agree = mod.offset, mod.best, mod.agree


def test_two_ways_of_the_same_length_give_the_exact_offset():
    # The other clock is 40 ahead, and each way takes 3.
    assert offset(10, 53, 55, 18) == (40, 3)
    # And 40 behind.
    assert offset(50, 13, 13, 56) == (-40, 3)


def test_the_error_is_never_larger_than_the_limit():
    rng = random.Random(1)
    closest = 0
    for _ in range(500):
        true, there, back = rng.uniform(-9, 9), rng.uniform(0, 1), rng.uniform(0, 1)
        t0, think = rng.uniform(0, 99), rng.uniform(0, 5)
        t1 = t0 + there + true
        t3 = t0 + there + think + back
        shift, error = offset(t0, t1, t1 + think, t3)
        assert error == pytest.approx((there + back) / 2)
        assert abs(shift - true) <= error + 1e-9
        closest = max(closest, abs(shift - true) / error)
    assert closest > 0.95


def test_the_quickest_answer_is_the_best():
    samples = [(0, 10, 10, 8), (100, 107, 108, 105), (200, 206, 209, 211)]
    assert best(samples) == (5.0, 2.0)
    assert best(samples[:1]) == (6, 4)


def test_the_largest_group_wins_and_not_the_most_exact_one():
    assert agree([(10, 2), (11, 2), (12, 2), (50, 0.5)]) == (10, 12, 3)
    assert agree([(3, 1)]) == (2, 4, 1)


def test_ranges_that_touch_have_a_point_in_common():
    assert agree([(1, 1), (3, 1)]) == (2, 2, 2)
    assert agree([(1, 1), (3, 1), (2, 0)]) == (2, 2, 3)


def test_of_two_equal_groups_the_first_one():
    assert agree([(10, 1), (0, 1), (10.5, 1), (0.5, 1)]) == (-0.5, 1, 2)
    assert agree([(9, 1), (0, 1)]) == (-1, 1, 1)


def test_a_range_inside_another():
    assert agree([(5, 5), (4, 1), (4.5, 0.25)]) == (4.25, 4.75, 3)


def test_random_ranges_against_every_point():
    rng = random.Random(2)
    for _ in range(300):
        answers = [
            (rng.randrange(20), rng.randrange(5)) for _ in range(rng.randint(1, 9))
        ]
        points = [i / 2 for i in range(-12, 60)]
        counts = [sum(s - e <= p <= s + e for s, e in answers) for p in points]
        low, high, count = agree(answers)
        first = counts.index(max(counts))
        last = first
        while last + 1 < len(points) and counts[last + 1] == max(counts):
            last += 1
        assert (low, high, count) == (points[first], points[last], max(counts))


def test_many_answers_are_no_problem():
    rng = random.Random(3)
    answers = [(rng.uniform(0, 100), rng.uniform(0, 5)) for _ in range(50_000)]
    began = time.thread_time()
    assert agree(answers)[2] > 1000
    assert time.thread_time() - began < 0.6
