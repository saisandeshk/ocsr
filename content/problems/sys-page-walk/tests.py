import random
from itertools import count

import pytest

from _load import load_solution

mod = load_solution(__file__)
Page, PageFault, Tlb = mod.Page, mod.PageFault, mod.Tlb
split, walk = mod.split, mod.walk
ROOT, KB4, MB2, GB1 = 0x9000, 1 << 12, 1 << 21, 1 << 30


def tables(pages):
    """Builds the tables for pages (virtual, physical, size, flags of each level)."""
    memory, free = {}, count(0x100000, 4096)
    for virtual, physical, size, flags in pages:
        table = ROOT
        for shift, flag in zip((39, 30, 21, 12), flags):
            at = table + 8 * ((virtual >> shift) % 512)
            if 1 << shift == size:
                memory[at] = physical | flag | (128 if size > KB4 else 0)
                break
            if at not in memory:
                memory[at] = next(free) | flag
            table = memory[at] // 4096 * 4096
    return memory


def small(n, start=0):
    return tables(
        [(start + i * KB4, 0x5000000 + 7 * i * KB4, KB4, [3] * 4) for i in range(n)]
    )


def test_split_gives_four_indices_and_the_offset():
    assert split(0) == ([0, 0, 0, 0], 0)
    assert split(0xFFFFFFFFFFFF) == ([511] * 4, 4095)
    address = (1 << 39) + (2 << 30) + (3 << 21) + (4 << 12) + 5
    assert split(address) == ([1, 2, 3, 4], 5)


def test_a_walk_follows_the_four_tables():
    memory = {0x9008: 0x1003, 0x1010: 0x2003, 0x2018: 0x3003, 0x3020: 0x777003}
    address = (1 << 39) + (2 << 30) + (3 << 21) + (4 << 12)
    assert walk(memory, ROOT, address + 5) == Page(address, 0x777000, KB4, True)


def test_a_hole_at_any_level_is_a_fault():
    address = (1 << 39) + (2 << 30) + (3 << 21) + (4 << 12) + 5
    memory = {0x9008: 0x1003, 0x1010: 0x2003, 0x2018: 0x3003, 0x3020: 0x777003}
    for at in memory:
        for broken in ({**memory, at: memory[at] & ~1}, {**memory, at: 0}):
            with pytest.raises(PageFault):
                walk(broken, ROOT, address)
        with pytest.raises(PageFault):
            walk({k: v for k, v in memory.items() if k != at}, ROOT, address)


def test_writing_needs_the_bit_on_every_level():
    for level in range(4):
        flags = [1 if i == level else 3 for i in range(4)]
        memory = tables([(0x7000, 0x40000, KB4, flags)])
        assert walk(memory, ROOT, 0x7ABC) == Page(0x7000, 0x40000, KB4, False)
        tlb = Tlb(memory, ROOT)
        assert tlb.translate(0x7ABC) == 0x40ABC
        with pytest.raises(PageFault):
            tlb.translate(0x7ABC, write=True)


def test_large_pages_end_the_walk_early():
    memory = tables(
        [(5 * MB2, 9 * MB2, MB2, [3, 3, 1]), (3 * GB1, 2 * GB1, GB1, [3, 3])]
    )
    assert walk(memory, ROOT, 5 * MB2 + 0x12345) == Page(5 * MB2, 9 * MB2, MB2, False)
    tlb = Tlb(memory, ROOT)
    assert tlb.translate(5 * MB2 + 0x12345) == 9 * MB2 + 0x12345
    assert tlb.reads == 3
    assert tlb.translate(3 * GB1 + 0x1234567) == 2 * GB1 + 0x1234567
    assert tlb.reads == 5


def test_bit_seven_and_high_bits_do_not_disturb_a_small_page():
    memory = {
        0x9000: 0x1083,
        0x1000: 0x2003,
        0x2000: 0x3003,
        0x3000: 1 << 63 | 0x777083,
    }
    assert walk(memory, ROOT, 0xFFF) == Page(0, 0x777000, KB4, True)


def test_a_page_in_the_tlb_costs_no_read():
    tlb = Tlb(small(3), ROOT)
    for address in (0, 8, 4095, 4096, 100, 8191):
        page, offset = divmod(address, 4096)
        assert tlb.translate(address, write=True) == 0x5000000 + 7 * page * KB4 + offset
    assert tlb.reads == 8


def test_the_page_that_was_unused_longest_is_replaced():
    tlb = Tlb(small(5), ROOT, entries=3)
    seen = []
    for page in (0, 1, 2, 0, 3, 0, 2, 1, 4, 2):
        before = tlb.reads
        tlb.translate(page * KB4)
        seen.append(tlb.reads - before)
    assert seen == [4, 4, 4, 0, 4, 0, 0, 4, 4, 0]


def test_large_and_small_pages_share_the_places():
    pages = [(i * MB2, i * MB2, MB2, [3] * 3) for i in range(3)]
    memory = tables([*pages, (4 * MB2, 0x7000, KB4, [3] * 4)])
    tlb = Tlb(memory, ROOT, entries=2)
    for address in (0, 100_000, MB2 + 5, 1, 4 * MB2, 77, 2 * MB2 - 1):
        tlb.translate(address)
    assert tlb.reads == 3 + 3 + 4 + 3


def test_the_tlb_keeps_what_the_tables_no_longer_say():
    memory = small(2)
    tlb = Tlb(memory, ROOT)
    assert tlb.translate(4100) == 0x5000000 + 7 * KB4 + 4
    memory.clear()
    memory.update(tables([(KB4, 0x33000, KB4, [3] * 4)]))
    assert tlb.translate(4100) == 0x5000000 + 7 * KB4 + 4
    tlb.flush()
    assert tlb.translate(4100) == 0x33004
    with pytest.raises(PageFault):
        tlb.translate(0)


def test_a_fault_leaves_no_trace_and_the_page_can_come_later():
    memory = small(1)
    tlb = Tlb(memory, ROOT)
    with pytest.raises(PageFault):
        tlb.translate(3 * KB4)
    memory.update(small(4))
    assert tlb.translate(3 * KB4) == 0x5000000 + 21 * KB4


def test_random_addresses_agree_with_a_plain_list():
    rng = random.Random(5)
    pages, where = [], {}
    for size in (KB4, MB2, GB1):
        for _ in range(12):
            area = rng.randrange(1 << 7) << 41 | {KB4: 0, MB2: 1, GB1: 2}[size] << 39
            virtual = area + rng.randrange((1 << 39) // size) * size
            physical = rng.randrange((1 << 45) // size) * size
            pages.append((virtual, physical, size, [3] * 4))
            where[virtual] = physical
    memory = tables(pages)
    tlb = Tlb(memory, ROOT, entries=5)
    for _ in range(500):
        virtual, physical, size, _ = rng.choice(pages)
        offset = rng.randrange(size)
        assert tlb.translate(virtual + offset) == where[virtual] + offset
