import random
import struct

from _load import load_solution

Page = load_solution(__file__).Page


def new(size=64):
    return Page(bytearray(size))


def by_hand(data):
    """What the bytes say, read without the solution. Two rows must not overlap."""
    (count,) = struct.unpack_from(">H", data, 0)
    rows, taken = [], set(range(2 + 4 * count))
    for slot in range(count):
        at, length = struct.unpack_from(">HH", data, 2 + 4 * slot)
        if not length:
            assert at == 0
            rows.append(None)
            continue
        place = set(range(at, at + length))
        assert not place & taken and max(place) < len(data)
        taken |= place
        rows.append(bytes(data[at : at + length]))
    return rows


def test_a_row_is_found_by_its_slot():
    page = new()
    assert page.insert(b"first") == 0 and page.insert(b"second one") == 1
    assert page.read(0) == b"first" and page.read(1) == b"second one"
    assert by_hand(page.data) == [b"first", b"second one"]


def test_everything_stands_in_the_bytes():
    data = bytearray(64)
    page = Page(data)
    page.insert(b"first")
    page.insert(b"second")
    page.delete(0)
    assert page.data is data and len(data) == 64
    again = Page(bytearray(data))
    assert again.read(0) is None and again.read(1) == b"second"
    assert again.insert(b"third") == 0


def test_a_page_that_somebody_else_has_written():
    data = bytearray(40)
    struct.pack_into(">HHHHHHH", data, 0, 3, 20, 4, 0, 0, 33, 7)
    data[20:24], data[33:40] = b"wxyz", b"seventh"
    page = Page(data)
    assert [page.read(i) for i in range(3)] == [b"wxyz", None, b"seventh"]
    assert page.insert(b"!" * 14) == 1
    assert by_hand(data) == [b"wxyz", b"!" * 14, b"seventh"]


def test_a_page_can_be_filled_to_the_last_byte():
    page = new(64)
    # 2 bytes for the count, and 4 for each slot.
    assert page.insert(b"x" * 59) is None and page.data == bytes(64)
    assert page.insert(b"x" * 50) == 0
    assert page.insert(b"y" * 5) is None and page.insert(b"y" * 4) == 1
    assert by_hand(page.data) == [b"x" * 50, b"y" * 4]
    assert page.insert(b"z") is None


def test_a_deleted_slot_is_used_again_first():
    page = new(100)
    for i in range(5):
        page.insert(bytes([65 + i]) * 3)
    page.delete(3)
    page.delete(1)
    assert page.insert(b"new") == 1 and page.insert(b"newer") == 3
    assert page.insert(b"last") == 5
    assert by_hand(page.data) == [b"AAA", b"new", b"CCC", b"newer", b"EEE", b"last"]


def test_the_other_slots_keep_their_numbers():
    page = new()
    for row in (b"a", b"b", b"c"):
        page.insert(row)
    page.delete(0)
    page.delete(2)
    page.delete(2)
    assert by_hand(page.data) == [None, b"b", None]
    assert page.read(0) is None and page.read(1) == b"b"


def test_small_gaps_together_are_enough():
    page = new(2 + 6 * 4 + 6 * 10)
    for i in range(6):
        assert page.insert(bytes([97 + i]) * 10) == i
    for slot in (0, 2, 4):
        page.delete(slot)
    assert page.insert(b"L" * 30) == 0
    assert by_hand(page.data)[1::2] == [b"b" * 10, b"d" * 10, b"f" * 10]
    assert page.insert(b"!") is None


def test_a_row_can_grow_and_shrink_in_its_slot():
    page = new(2 + 3 * 4 + 40)
    for row in (b"a" * 10, b"b" * 10, b"c" * 10):
        page.insert(row)
    assert page.update(1, b"B" * 20) is True and page.read(1) == b"B" * 20
    assert page.update(1, b"B" * 21) is False and page.read(1) == b"B" * 20
    assert page.update(0, b"A") is True and page.update(1, b"B" * 29) is True
    assert by_hand(page.data) == [b"A", b"B" * 29, b"c" * 10]


def test_a_place_beyond_255_needs_both_bytes():
    page = new(4096)
    rows = [bytes([i % 250 + 1]) * (300 + i) for i in range(12)]
    assert [page.insert(row) for row in rows] == list(range(12))
    assert by_hand(page.data) == rows


def test_what_cannot_be_done_changes_nothing():
    page = new(50)
    page.insert(b"q" * 30)
    before = bytes(page.data)
    assert page.insert(b"r" * 20) is None and page.update(0, b"s" * 45) is False
    assert bytes(page.data) == before


def test_a_long_life_agrees_with_a_list():
    rng, page, want, full = random.Random(0), new(300), [], 0
    for _ in range(3000):
        row = bytes([rng.randrange(1, 256)]) * rng.randint(1, 40)
        there = [i for i, r in enumerate(want) if r]
        what = rng.random()
        if what < 0.5:
            slot = want.index(None) if None in want else len(want)
            plan = want[:slot] + [row] + want[slot + 1 :]
            fits = 2 + 4 * len(plan) + sum(len(r) for r in plan if r) <= 300
            assert page.insert(row) == (slot if fits else None)
            want = plan if fits else want
            full += not fits
        elif there and what < 0.8:
            slot = rng.choice(there)
            page.delete(slot)
            want[slot] = None
        elif there:
            slot = rng.choice(there)
            plan = want[:slot] + [row] + want[slot + 1 :]
            fits = 2 + 4 * len(plan) + sum(len(r) for r in plan if r) <= 300
            assert page.update(slot, row) is fits
            want = plan if fits else want
        assert by_hand(page.data) == want
    assert full > 100
