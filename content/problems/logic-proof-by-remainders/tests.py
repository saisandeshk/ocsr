import time
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
reachable, obstacle = mod.reachable, mod.obstacle

SQUARES, CUBES = [(1, 2)], [(1, 3)]


def values(terms, size):
    """What the left side can be, for all unknowns from -size to size."""
    tries = product(range(-size, size + 1), repeat=len(terms))
    return {sum(c * x**k for (c, k), x in zip(terms, xs)) for xs in tries}


def test_squares_leave_few_remainders():
    assert reachable(SQUARES, 4) == {0, 1}
    assert reachable(SQUARES, 8) == {0, 1, 4}
    assert reachable(SQUARES, 7) == {0, 1, 2, 4}


def test_sums_of_squares_and_of_cubes():
    assert reachable(SQUARES * 2, 4) == {0, 1, 2}
    assert reachable(SQUARES * 3, 8) == {0, 1, 2, 3, 4, 5, 6}
    assert reachable(CUBES * 3, 9) == {0, 1, 2, 3, 6, 7, 8}


def test_factors_and_negative_ones_count():
    assert reachable([(6, 1)], 9) == {0, 3, 6}
    assert reachable([(-1, 2)], 4) == {0, 3}
    assert reachable([(5, 2), (-3, 4)], 1) == {0}


def test_the_remainders_agree_with_real_sums():
    for terms in ([(1, 3), (-2, 2)], [(3, 2), (5, 3)], [(1, 4), (1, 4), (-1, 2)]):
        for m in (2, 5, 9, 12):
            assert reachable(terms, m) == {v % m for v in values(terms, m)}


def test_the_smallest_divisor_that_proves_it():
    assert obstacle(SQUARES * 2, 1_000_003, 50) == 4
    assert obstacle(SQUARES * 2, 21, 50) == 9
    assert obstacle(SQUARES * 3, 7, 50) == 8
    assert obstacle(CUBES * 3, 4, 50) == 9 == obstacle(CUBES * 3, -4, 50)
    assert obstacle([(2, 1)], 7, 50) == 2


def test_the_limit_itself_is_tried():
    assert obstacle(SQUARES * 3, 7, 8) == 8
    assert obstacle(SQUARES * 3, 7, 7) is None


def test_no_obstacle_where_there_is_a_solution():
    for terms in (SQUARES * 2, CUBES * 2, [(1, 3), (-2, 2)], [(7, 2), (-1, 3)]):
        for n in sorted(values(terms, 6)):
            assert obstacle(terms, n, 30) is None, (terms, n)


def test_two_squares_are_decided_completely():
    # For sums of two squares, every number that is none has an obstacle.
    sums = values(SQUARES * 2, 8)
    for n in range(50):
        assert (obstacle(SQUARES * 2, n, 100) is None) == (n in sums), n


def test_no_obstacle_is_no_proof_of_a_solution():
    assert obstacle(SQUARES * 4, -1, 100) is None
    assert obstacle(CUBES * 3, 114, 100) is None


def test_four_unknowns_do_not_take_long():
    start = time.thread_time()
    assert obstacle([(1, 2), (1, 3), (1, 4), (1, 5)], 3, 100) is None
    assert time.thread_time() - start < 2
