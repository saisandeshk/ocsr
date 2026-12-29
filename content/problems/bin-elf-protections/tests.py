import random
import struct

import pytest

from _load import load_solution

mod = load_solution(__file__)
segments, protections = mod.segments, mod.protections

LOAD, NOTE, STACK, RELRO = 1, 4, 0x6474E551, 0x6474E552


def elf(rows, kind=3, table=64, size=56, count=None, extra=100):
    """A file with a table of (type, flags, offset, in_file, in_memory).
    The addresses in between are large, so that nobody takes them for sizes."""
    head = b"\x7fELF\x02\x01\x01" + bytes(9) + struct.pack("<HHI", kind, 62, 1)
    head += struct.pack("<QQQ", 0x401000, table, 7777) + struct.pack("<IH", 0, 64)
    head += struct.pack("<HHHHH", size, len(rows) if count is None else count, 0, 0, 0)
    body = b"".join(
        struct.pack("<IIQQQQQQ", t, f, at, 0x401000, 0x402000, a, b, 4096)
        for t, f, at, a, b in rows
    )
    return head + bytes(table - 64) + body + bytes(extra)


def refused(data):
    for read in (segments, protections):
        with pytest.raises(ValueError):
            read(data)
    return True


def test_the_table_is_read_in_its_order():
    rows = [(LOAD, 5, 0, 200, 200), (NOTE, 4, 70, 16, 0), (LOAD, 6, 200, 20, 5000)]
    got = segments(elf(rows))
    assert [tuple(s) for s in got] == rows
    assert got[2].flags == 6 and got[2].in_memory == 5000


def test_the_table_can_stand_anywhere():
    rows = [(LOAD, 4, 64, 8, 8)]
    assert [tuple(s) for s in segments(elf(rows, table=80))] == rows
    assert [tuple(s) for s in segments(elf(rows, table=1000, extra=0))] == rows


def test_a_file_without_a_table_has_no_segments():
    assert segments(elf([], extra=0)) == []
    # The size of an entry and the place of the table then mean nothing.
    assert segments(elf([], size=0)) == []
    data = bytearray(elf([]))
    data[32:40] = b"\xff" * 8
    assert segments(bytes(data)) == []


def test_other_files_are_refused():
    good = elf([(LOAD, 5, 0, 8, 8)])
    assert len(segments(good)) == 1
    for at, value in ((0, 0), (1, 0x65), (3, 0x47), (4, 1), (5, 2)):
        assert refused(good[:at] + bytes([value]) + good[at + 1 :])
    for n in (0, 3, 6, 40, 63):
        assert refused(good[:n])
    assert refused(b"#!/bin/sh\n" * 20)


def test_a_table_that_leaves_the_file_is_refused():
    rows = [(LOAD, 5, 0, 8, 8)] * 3
    assert len(segments(elf(rows, extra=0))) == 3
    assert refused(elf(rows, extra=0)[:-1])
    assert refused(elf(rows, count=4, extra=55)) and refused(elf(rows, count=65535))
    data = bytearray(elf(rows))
    data[32:40] = b"\xff" * 8
    assert refused(bytes(data))


def test_entries_of_another_size_are_refused():
    for size in (0, 32, 55, 64):
        assert refused(elf([(LOAD, 5, 0, 8, 8)], size=size))


def test_each_part_has_to_end_inside_the_file():
    n = len(elf([(LOAD, 4, 0, 0, 0)]))
    for type in (LOAD, NOTE, STACK, 99):
        for at, size in ((0, n), (n - 1, 1), (n, 0)):
            assert len(segments(elf([(type, 4, at, size, size)]))) == 1
        for at, size in ((0, n + 1), (n - 1, 2), (n + 1, 0), (2**64 - 8, 16)):
            assert refused(elf([(type, 4, at, size, 2**64 - 1)]))


def test_a_part_must_fit_into_its_memory():
    assert refused(elf([(LOAD, 6, 0, 9, 8)]))
    assert len(segments(elf([(NOTE, 4, 0, 9, 0)]))) == 1


def test_a_well_protected_program():
    rows = [(LOAD, 5, 0, 8, 8), (LOAD, 6, 8, 8, 80), (STACK, 6, 0, 0, 0)]
    got = protections(elf(rows + [(RELRO, 4, 8, 8, 8)]))
    assert got == {
        "any_address": True,
        "stack_not_executable": True,
        "no_writable_code": True,
        "read_only_after_start": True,
    }
    assert all(type(v) is bool for v in got.values())


def test_each_protection_is_missed_by_itself():
    def of(rows, kind=3):
        return [name for name, on in protections(elf(rows, kind)).items() if not on]

    good = [(LOAD, 5, 0, 8, 8), (STACK, 6, 0, 0, 0), (RELRO, 4, 0, 8, 8)]
    assert of(good) == [] and of(good, kind=2) == ["any_address"]
    assert of([good[0], good[2]]) == ["stack_not_executable"]
    assert of([(STACK, 7, 0, 0, 0), good[0], good[2]]) == ["stack_not_executable"]
    assert of(good + [(STACK, 7, 0, 0, 0)]) == ["stack_not_executable"]
    assert of(good + [(LOAD, 3, 0, 8, 8)]) == ["no_writable_code"]
    assert of(good[:2]) == ["read_only_after_start"]
    # Only parts that are loaded can be writable code.
    assert of(good + [(NOTE, 7, 0, 8, 8)]) == []


def test_random_changes_raise_nothing_but_a_value_error():
    rng = random.Random(0)
    good = elf([(LOAD, 5, 0, 8, 8), (LOAD, 6, 8, 8, 80), (STACK, 6, 0, 0, 0)])
    for _ in range(3000):
        data = bytearray(good[: rng.choice([len(good), rng.randrange(len(good))])])
        for _ in range(rng.randrange(4)):
            if data:
                data[rng.randrange(len(data))] = rng.randrange(256)
        try:
            found = segments(bytes(data))
        except ValueError:
            continue
        assert all(s.offset + s.in_file <= len(data) for s in found)
