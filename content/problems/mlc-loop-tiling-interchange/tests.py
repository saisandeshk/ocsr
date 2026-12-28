import inspect
import itertools

from _load import load_solution

mod = load_solution(__file__)
trace, misses = mod.trace, mod.misses


def steps(n, order, tile=None):
    """(i, j, k) of each step, from the addresses of A and B."""
    a = list(trace(n, order, tile))
    return [(x // n, (y - n * n) % n, x % n) for x, y in zip(a[::3], a[1::3])]


def test_the_accesses_of_a_small_product():
    # n = 2: A at 0, B at 4, C at 8. The first steps of ijk have k = 0 and k = 1.
    assert list(itertools.islice(trace(2, "ijk"), 6)) == [0, 4, 8, 1, 6, 8]


def test_the_first_letter_is_the_outermost_loop():
    # With kij, the second step has j = 1; with jki, i = 1.
    assert list(itertools.islice(trace(2, "kij"), 3, 6)) == [0, 5, 9]
    assert list(itertools.islice(trace(2, "jki"), 3, 6)) == [2, 4, 10]


def test_every_order_makes_the_same_accesses():
    want = sorted(trace(4, "ijk"))
    assert len(want) == 3 * 64
    for order in map("".join, itertools.permutations("ijk")):
        assert sorted(trace(4, order)) == want


def test_tiles_make_the_same_accesses_too():
    # 5 is divided by neither 2 nor 3, so there are smaller tiles at the edges.
    want = sorted(trace(5, "ijk"))
    for order in ("ikj", "jki"):
        for tile in (1, 2, 3, 4):
            assert sorted(trace(5, order, tile)) == want


def test_the_steps_inside_a_tile_and_from_tile_to_tile():
    got = steps(4, "ikj", 2)
    # The first tile, with j as the fastest loop, then the next one along j.
    assert got[:8] == [
        (0, 0, 0),
        (0, 1, 0),
        (0, 0, 1),
        (0, 1, 1),
        (1, 0, 0),
        (1, 1, 0),
        (1, 0, 1),
        (1, 1, 1),
    ]
    assert got[8] == (0, 2, 0) and got[16] == (0, 0, 2) and got[32] == (2, 0, 0)


def test_a_tile_is_finished_before_the_next_one_begins():
    for order in ("ijk", "kji"):
        tiles = [tuple(x // 3 for x in s) for s in steps(7, order, 3)]
        runs = [t for t, _ in itertools.groupby(tiles)]
        assert len(runs) == len(set(runs)) == 27


def test_a_tile_as_large_as_the_matrix_changes_nothing():
    assert (
        list(trace(4, "jki", 4)) == list(trace(4, "jki", 100)) == list(trace(4, "jki"))
    )


def test_the_trace_is_not_kept_in_a_list():
    assert (
        inspect.isgenerator(trace(10**6, "ikj"))
        and next(iter(trace(10**6, "ikj"))) == 0
    )


def test_neighbors_come_with_their_line():
    assert (
        misses(range(16), lines=4, width=8) == 2
        and misses(range(0, 128, 8), lines=4, width=8) == 16
    )
    assert misses([], lines=4, width=8) == 0


def test_the_line_that_was_not_used_for_the_longest_time_goes():
    # Lines 0, 1, 2 fill the cache. 0 is used again, so 3 takes the place of 1.
    assert misses([0, 1, 2, 0, 3, 0], lines=3, width=1) == 4
    assert misses([0, 1, 2, 0, 3, 1], lines=3, width=1) == 5


def test_a_loop_that_is_one_line_too_long_never_hits():
    assert misses(list(range(5)) * 10, lines=4, width=1) == 50
    assert misses(list(range(4)) * 10, lines=4, width=1) == 4


def test_the_good_order_is_far_better_and_tiles_are_better_still():
    count = {
        order: misses(trace(48, order), lines=32, width=8)
        for order in ("ijk", "jki", "ikj")
    }
    assert count["ikj"] * 5 < count["ijk"] < count["jki"]
    assert misses(trace(48, "ikj", 8), lines=32, width=8) * 3 < count["ikj"]


def test_with_a_cache_for_everything_the_order_does_not_matter():
    assert {
        misses(trace(8, order), lines=24, width=8) for order in ("ijk", "jki", "ikj")
    } == {24}
