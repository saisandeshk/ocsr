import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
hexdump, number, text = mod.hexdump, mod.number, mod.text


def test_a_full_line_of_the_dump():
    assert hexdump(bytes(range(60, 76))) == (
        "00000000  3c 3d 3e 3f 40 41 42 43  44 45 46 47 48 49 4a 4b  |<=>?@ABCDEFGHIJK|"
    )


def test_a_short_line_is_filled_with_spaces():
    for n in range(1, 16):
        line = hexdump(b"a" * n)
        assert line.index("|") == 60 and line.endswith("  |" + "a" * n + "|")
    assert hexdump(b"\x01\x02\x03") == "00000000  01 02 03" + " " * 42 + "|...|"
    assert hexdump(b"123456789")[10:37] == "31 32 33 34 35 36 37 38  39"


def test_only_visible_codes_become_letters():
    dump = hexdump(bytes([31, 32, 33, 126, 127, 128, 0, 255, 10]))
    assert dump.endswith("|. !~.....|")


def test_the_addresses_go_on_from_the_start():
    lines = hexdump(bytes(40), start=0xFFF0).split("\n")
    assert [line[:10] for line in lines] == ["0000fff0  ", "00010000  ", "00010010  "]
    assert len(hexdump(bytes(32)).split("\n")) == 2 and hexdump(b"") == ""


def test_the_first_byte_counts_least():
    data = bytes([1, 2, 3, 0])
    assert number(data, 0, 1) == 1 and number(data, 0, 2) == 513
    assert number(data, 1, 2) == 770 and number(data, 0, 4) == 197121


def test_the_highest_bit_makes_a_signed_number_negative():
    assert number(b"\xff\xff", 0, 2, signed=True) == -1
    assert number(b"\x00\x80", 0, 2, signed=True) == -32768
    assert number(b"\xff\x7f", 0, 2, signed=True) == 32767
    assert number(b"\x80\x00", 0, 2, signed=True) == 128
    assert number(b"\x00\x80", 0, 2) == 32768


def test_numbers_agree_with_those_of_python():
    rng = random.Random(0)
    data = rng.randbytes(64)
    for _ in range(300):
        size = rng.randint(1, 9)
        at = rng.randint(0, 64 - size)
        for signed in (False, True):
            want = int.from_bytes(data[at : at + size], "little", signed=signed)
            assert number(data, at, size, signed) == want


def test_a_number_has_to_lie_inside():
    data = bytes(8)
    assert number(data, 4, 4) == 0 and number(data, 7, 1) == 0
    for at, size in (
        (5, 4),
        (8, 1),
        (100, 4),
        (-4, 4),
        (-1, 1),
        (0, 9),
        (2, 0),
        (2, -1),
    ):
        with pytest.raises(ValueError):
            number(data, at, size)


def test_a_text_ends_before_the_zero():
    data = b"ab\x00\x00cde\x00f\x00"
    assert text(data, 0) == b"ab" and text(data, 1) == b"b"
    assert text(data, 2) == b"" and text(data, 4) == b"cde" and text(data, 8) == b"f"
    assert text(b"\x00ab\x00", 0) == b""


def test_a_text_without_an_end_is_refused():
    for data, at in ((b"abc", 0), (b"a\x00bc", 2), (b"", 0)):
        with pytest.raises(ValueError):
            text(data, at)


def test_a_text_cannot_begin_outside():
    for at in (-1, -4, 4, 99):
        with pytest.raises(ValueError):
            text(b"abc\x00", at)
