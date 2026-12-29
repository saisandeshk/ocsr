import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
allow, first_bad, Heap, Report = mod.allow, mod.first_bad, mod.Heap, mod.Report


def report(do, *args):
    """The kind and the address of the report, or None if there was none."""
    try:
        do(*args)
    except Report as r:
        return r.kind, r.address
    return None


def test_the_shadow_of_a_block_of_20_bytes():
    shadow = bytearray(b"\xfa" * 6)
    allow(shadow, 8, 20)
    assert shadow == bytes([0xFA, 0, 0, 4, 0xFA, 0xFA])
    allow(shadow, 32, 8)
    assert shadow == bytes([0xFA, 0, 0, 4, 0, 0xFA])


def test_each_single_address_of_a_shadow():
    shadow = bytearray([0xFA, 0, 3, 0xFD, 7])
    usable = [a for a in range(40) if first_bad(shadow, a, 1) is None]
    assert usable == [*range(8, 19), *range(32, 39)]


def test_the_first_bad_one_of_several():
    shadow = bytearray([0, 3, 0, 0xFA])
    assert first_bad(shadow, 0, 11) is None and first_bad(shadow, 0, 12) == 11
    # The group behind is all right again, and the access has crossed three bad bytes.
    assert first_bad(shadow, 4, 14) == 11 and first_bad(shadow, 13, 6) == 13
    assert first_bad(shadow, 16, 8) is None and first_bad(shadow, 16, 9) == 24


def test_blocks_lie_apart_with_red_zones_between():
    heap = Heap(160, 1)
    assert [heap.malloc(n) for n in (8, 1, 17, 30)] == [16, 40, 64, 104]
    want = "fafa 00 fafa 01 fafa 000001 fafa 00000006 fafafa"
    assert heap.shadow == bytes.fromhex(want)


def test_a_loop_that_goes_one_too_far():
    heap = Heap(200, 1)
    p = heap.malloc(40)
    heap.malloc(40)
    assert all(report(heap.access, p + 4 * i, 4) is None for i in range(10))
    assert report(heap.access, p + 40, 4) == ("heap-buffer-overflow", p + 40)
    assert report(heap.access, p - 1, 1) == ("heap-buffer-overflow", p - 1)
    q = heap.malloc(13)
    assert report(heap.access, q + 8, 8) == ("heap-buffer-overflow", q + 13)


def test_a_block_that_was_freed():
    heap = Heap(200, 2)
    p, q = heap.malloc(13), heap.malloc(8)
    heap.free(p)
    assert heap.shadow[p // 8 : p // 8 + 3] == bytes([0xFD, 0xFD, 0xFA])
    assert report(heap.access, p + 5, 1) == ("heap-use-after-free", p + 5)
    assert report(heap.access, q, 8) is None


def test_wrong_calls_of_free_change_nothing():
    heap = Heap(200, 2)
    p, q = heap.malloc(24), heap.malloc(8)
    heap.free(p)
    before = bytes(heap.shadow)
    assert report(heap.free, p) == ("double-free", p)
    assert report(heap.free, q + 4) == ("bad-free", q + 4)
    assert report(heap.free, 0) == ("bad-free", 0)
    assert heap.shadow == before and report(heap.access, q, 8) is None


def test_a_freed_block_waits_before_it_is_given_out_again():
    heap = Heap(400, 1)
    p, q, r = heap.malloc(20), heap.malloc(20), heap.malloc(40)
    heap.free(p)
    fresh = heap.malloc(20)
    assert fresh not in (p, q, r)
    heap.free(q)  # now p leaves the quarantine
    assert report(heap.access, p, 1) == ("heap-use-after-free", p)
    assert report(heap.free, p) == ("double-free", p)
    assert heap.malloc(40) not in (p, q, r)
    assert heap.malloc(17) == p
    # The old pointer to p is still used, and nothing is found any more.
    assert report(heap.access, p, 17) is None
    assert report(heap.access, p + 17, 1) == ("heap-buffer-overflow", p + 17)
    heap.free(p)
    assert heap.malloc(24) == q


def test_the_one_that_left_first_is_taken_first():
    heap = Heap(400, 0)
    a, b, c = (heap.malloc(8) for _ in range(3))
    for p in (b, c, a):
        heap.free(p)
    assert [heap.malloc(8) for _ in range(4)] == [b, c, a, c + 24]


def test_what_is_missed_and_why():
    heap = Heap(400, 1)
    p, q = heap.malloc(8), heap.malloc(64)
    # Far over the red zone, into a block that somebody else has.
    assert p + 32 in range(q, q + 64) and report(heap.access, p + 32, 4) is None
    with pytest.raises(Report):
        heap.access(p + 20, 4)


def test_random_heaps_agree_with_a_list_of_owners():
    rng = random.Random(4)
    heap, blocks = Heap(80_000, 3), {}
    for _ in range(400):
        if blocks and rng.random() < 0.45:
            address = rng.choice(list(blocks))
            heap.free(address)
            del blocks[address]
        else:
            n = rng.randint(1, 30)
            blocks[heap.malloc(n)] = n
        usable = {a + i for a, n in blocks.items() for i in range(n)}
        assert len(usable) == sum(blocks.values())
        start = rng.choice([*usable, 5]) - rng.randint(0, 9) if usable else 16
        n = rng.randint(1, 16)
        start = max(start, 0)
        want = next((a for a in range(start, start + n) if a not in usable), None)
        got = report(heap.access, start, n)
        assert (got and got[1]) == want
