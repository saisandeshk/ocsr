import random
import struct

import pytest

from _load import load_solution

mod = load_solution(__file__)
Section, place, link, run = mod.Section, mod.place, mod.link, mod.run

MAIN = bytes.fromhex("4883ec088b3d00000000e8000000000305000000004883c408c3")
TWICE = bytes.fromhex("8b05000000008d0478c3")


def program(half=21, scale=5):
    holes = [
        (6, "PC32", "half", -4),
        (11, "PC32", "twice", -4),
        (17, "PC32", "scale", -4),
    ]
    return [
        Section(MAIN, {"main": 0}, holes),
        Section(TWICE, {"twice": 0}, [(2, "PC32", "scale", -4)]),
        Section(
            bytes(8) + struct.pack("<i", half), {"half": 8}, [(0, "64", "half", 0)]
        ),
        Section(struct.pack("<i", scale), {"scale": 0}, []),
    ]


def test_sections_begin_at_multiples_of_sixteen():
    sections = [Section(bytes(n), {}, []) for n in (1, 16, 17, 0, 3)]
    starts, symbols = place(sections, 0x1000)
    assert starts == [0x1000, 0x1010, 0x1020, 0x1040, 0x1040]
    assert symbols == {}


def test_names_get_the_address_of_their_section_plus_the_offset():
    sections = [
        Section(bytes(20), {"a": 0, "b": 7}, []),
        Section(bytes(9), {"c": 8}, []),
    ]
    assert place(sections, 0x40)[1] == {"a": 0x40, "b": 0x47, "c": 0x68}


def test_without_holes_the_bytes_are_laid_side_by_side():
    sections = [Section(b"\x01\x02\x03", {}, []), Section(b"\x04", {}, [])]
    assert link(sections, 0x2000) == b"\x01\x02\x03" + bytes(13) + b"\x04"
    assert link([], 0) == b""


def test_a_call_gets_the_distance_from_its_end():
    call = Section(b"\x90\xe8\0\0\0\0\xc3", {}, [(2, "PC32", "f", -4)])
    image = link([call, Section(b"\xc3", {"f": 0}, [])], 0x1000)
    assert image[2:6] == struct.pack("<i", 0x1010 - 0x1006)
    back = link([Section(b"\x90\x90\xc3", {"f": 1}, []), call], 0x1000)
    assert back[0x12:0x16] == struct.pack("<i", 0x1001 - 0x1016)


def test_absolute_holes_hold_the_address_itself():
    holes = [(0, "32", "x", 0), (4, "64", "x", 12), (12, "32", "x", -1)]
    image = link([Section(b"\xff" * 17, {"x": 16}, holes)], 0x80000000)
    assert image[:4] == struct.pack("<I", 0x80000010)
    assert image[4:12] == struct.pack("<Q", 0x8000001C)
    assert image[12:] == struct.pack("<I", 0x8000000F) + b"\xff"


def test_the_linked_program_runs_at_any_address():
    for base, half, scale in (
        (0x401000, 21, 5),
        (0, -3, 100),
        (0x7F0000000000, 1000, 1),
    ):
        sections = program(half, scale)
        image = link(sections, base)
        symbols = place(sections, base)[1]
        assert run(image, base, symbols["main"]) == 2 * half + 2 * scale
        assert struct.unpack_from("<Q", image, 0x30)[0] == symbols["half"]


def test_the_order_of_the_sections_does_not_change_the_result():
    sections = program()
    for seed in range(10):
        random.Random(seed).shuffle(sections)
        image = link(sections, 0x5000)
        assert run(image, 0x5000, place(sections, 0x5000)[1]["main"]) == 52


def test_names_outside_are_used_only_if_nobody_defines_them():
    code = Section(bytes(8), {"near": 0}, [(0, "32", "near", 0), (4, "32", "far", 2)])
    image = link([code], 0x1000, {"near": 0x99, "far": 0x9000})
    assert image == struct.pack("<II", 0x1000, 0x9002)
    with pytest.raises(KeyError):
        link([code], 0x1000)


def test_a_call_does_not_reach_farther_than_two_gigabytes():
    call = [Section(b"\xe8\0\0\0\0", {}, [(1, "PC32", "f", -4)])]
    end = 0x401005
    assert link(call, 0x401000, {"f": end + 2**31 - 1})[1:] == b"\xff\xff\xff\x7f"
    assert link(call, 2**31, {"f": 5})[1:] == b"\0\0\0\x80"
    for base, target in (
        (0x401000, end + 2**31),
        (2**31, 4),
        (0x401000, 0x7FFFF7C00000),
    ):
        with pytest.raises(OverflowError):
            link(call, base, {"f": target})
    for target in (2**32, -1):
        with pytest.raises(OverflowError):
            link([Section(bytes(4), {}, [(0, "32", "f", 0)])], 0, {"f": target})


def test_the_sections_stay_as_they_were():
    sections, copy = program(), program()
    link(sections, 0x401000)
    link(sections, 0x601000)
    assert sections == copy
