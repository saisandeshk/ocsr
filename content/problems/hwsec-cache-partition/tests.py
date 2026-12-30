import math
import random

from _load import load_solution

mod = load_solution(__file__)
Cache, watch, leaked_bits = mod.Cache, mod.watch, mod.leaked_bits


def hits(cache, who, addresses):
    return [cache.access(who, a) for a in addresses]


def test_neighbors_in_a_line_come_together():
    c = Cache(sets=4, ways=2, width=16)
    assert hits(c, "a", [0, 15, 16, 31, 0]) == [False, True, False, True, True]


def test_the_longest_unused_line_goes():
    # One set of 2 lines: 0, 1, 0 again, so 2 takes the place of 1.
    c = Cache(sets=1, ways=2, width=1)
    assert hits(c, "a", [0, 1, 0, 2, 0, 1]) == [False, False, True, False, True, False]


def test_a_line_that_is_there_pushes_nothing_out():
    c = Cache(sets=1, ways=3, width=1)
    assert hits(c, "a", [0, 1, 2, 2, 1, 0]) == [False] * 3 + [True] * 3
    # Compared with a list for each set, the oldest line in front.
    rng, c, rows = random.Random(1), Cache(sets=2, ways=3, width=4), {0: [], 1: []}
    for _ in range(2000):
        address = rng.randrange(40)
        line = address // 4
        row = rows[line % 2]
        assert c.access("a", address) == (line in row)
        rows[line % 2] = [n for n in row if n != line][-2:] + [line]


def test_lines_of_different_sets_do_not_compete():
    c = Cache(sets=3, ways=1, width=4)
    assert hits(c, "a", [0, 4, 8, 0, 4, 8]) == [False] * 3 + [True] * 3
    # Address 12 is line 3, and belongs to set 0 again.
    assert hits(c, "a", [12, 4, 8, 0]) == [False, True, True, False]


def test_the_same_address_of_two_programs_is_not_the_same_line():
    c = Cache(sets=2, ways=4, width=8)
    assert hits(c, "a", [0]) == [False] and hits(c, "b", [0]) == [False]
    assert hits(c, "a", [0]) == [True] and hits(c, "b", [0]) == [True]


def test_without_parts_one_program_pushes_out_another():
    c = Cache(sets=1, ways=2, width=1)
    assert c.room("a") == c.room("b") == 2
    hits(c, "a", [0, 1])
    hits(c, "b", [7])
    assert hits(c, "a", [1, 0]) == [True, False]


def test_with_parts_only_the_own_lines_go():
    c = Cache(sets=1, ways=4, width=1, parts={"a": 1, "b": 3})
    assert c.room("a") == 1 and c.room("b") == 3
    hits(c, "a", [0])
    hits(c, "b", range(10))
    assert hits(c, "a", [0, 1, 0]) == [True, False, False]
    assert hits(c, "b", [7, 8, 9, 6]) == [True, True, True, False]


def test_who_has_a_part_behaves_like_the_owner_of_a_small_cache():
    rng = random.Random(0)
    shared = Cache(sets=4, ways=8, width=2, parts={"a": 3, "b": 5})
    alone = {"a": Cache(4, 3, 2), "b": Cache(4, 5, 2)}
    for _ in range(3000):
        who, address = rng.choice("ab"), rng.randrange(60)
        assert shared.access(who, address) == alone[who].access(who, address)


def test_who_watches_sees_the_sets_that_were_used():
    for ways in (1, 2, 4):
        c = Cache(sets=8, ways=ways, width=16)
        assert watch(c, lambda: None) == ()
        used = lambda: hits(c, "bank", [16 * 5, 16 * 8 + 3, 16 * 13])
        assert watch(c, used) == (0, 5)
        assert watch(c, lambda: hits(c, "bank", [16 * 7])) == (7,)


def test_a_partition_leaves_nothing_to_see():
    c = Cache(sets=8, ways=4, width=16, parts={"eve": 1, "bank": 3})
    assert watch(c, lambda: hits(c, "bank", range(0, 2000, 16))) == ()


def test_the_bits_of_some_observations():
    assert leaked_bits([(1,)] * 8) == 0
    assert math.isclose(leaked_bits([(i,) for i in range(8)]), 3)
    assert math.isclose(leaked_bits([(), (), (), (3,)]), 2 - 0.75 * math.log2(3))


def test_the_width_of_a_line_decides_how_much_a_table_gives_away():
    for width, bits in ((32, 5), (64, 4), (128, 3)):
        seen = []
        for secret in range(256):
            c = Cache(sets=64, ways=2, width=width)
            seen.append(watch(c, lambda: c.access("bank", 4 * secret)))
        assert math.isclose(leaked_bits(seen), bits)


def test_a_table_larger_than_the_cache_wraps_around():
    # 64 lines on 16 sets: four lines look the same, so 4 bits and not 6.
    seen = []
    for line in range(64):
        c = Cache(sets=16, ways=2, width=64)
        seen.append(watch(c, lambda: c.access("bank", 64 * line)))
    assert math.isclose(leaked_bits(seen), 4)
