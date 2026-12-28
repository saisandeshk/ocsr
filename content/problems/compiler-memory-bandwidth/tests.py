import math

from _load import load_solution

mod = load_solution(__file__)
home, seconds, best_block = mod.home, mod.seconds, mod.best_block

INF = math.inf
# Round numbers: a small cache with 100 bytes per second, a larger one with 50,
# the memory with 10.
LEVELS = [("near", 10, 100), ("far", 40, 50), ("memory", INF, 10)]


def test_the_home_is_the_first_level_with_room():
    assert [home(s, LEVELS)[0] for s in (1, 10, 11, 40, 41, 1e12)] == [
        "near",
        "near",
        "far",
        "far",
        "memory",
        "memory",
    ]


def test_one_piece_that_fits_nowhere_is_read_from_the_memory():
    # 100 bytes, three passes of 10 seconds each, and three starts.
    assert math.isclose(seconds(100, 3, 100, LEVELS, start=1), 33)


def test_only_the_first_pass_over_a_piece_waits():
    # Ten pieces of 10 bytes: 1 second for the first pass over each,
    # and 0.1 for each of the two others.
    assert math.isclose(seconds(100, 3, 10, LEVELS, start=1e-9), 12, rel_tol=1e-6)


def test_every_pass_over_every_piece_has_a_start():
    assert math.isclose(
        seconds(100, 3, 10, LEVELS, start=2) - seconds(100, 3, 10, LEVELS, start=1), 30
    )


def test_the_last_piece_can_have_a_home_of_its_own():
    # 45 bytes in pieces of 40: 4 + 0.8 seconds for the first one,
    # 0.5 + 0.05 for the other.
    assert math.isclose(seconds(45, 2, 40, LEVELS, start=1e-9), 5.35, rel_tol=1e-6)


def test_a_block_larger_than_the_array_is_the_whole_array():
    assert math.isclose(seconds(8, 2, 40, LEVELS, start=1), 0.8 + 0.08 + 2)


def test_the_best_block_depends_on_the_starts():
    assert best_block(400, 10, LEVELS, start=1e-3)[0] == 10
    size, time = best_block(400, 10, LEVELS, start=0.2)
    assert size == 40 and math.isclose(time, seconds(400, 10, 40, LEVELS, 0.2))
    assert best_block(400, 10, LEVELS, start=100)[0] == 400


def test_a_single_pass_needs_no_pieces():
    assert best_block(400, 1, LEVELS, start=1) == (400, 41)


def test_a_small_array_is_its_own_block():
    assert best_block(8, 5, LEVELS, start=1)[0] == 8


def test_with_equal_times_the_smaller_one_wins():
    twins = [("a", 10, 100), ("b", 20, 100), ("memory", INF, 100)]
    # Every level is as fast as the others, and a start costs next to nothing.
    assert best_block(40, 2, twins, start=1e-300)[0] == 10
