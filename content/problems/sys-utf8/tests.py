import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
to_bytes, to_codes = mod.to_bytes, mod.to_codes

# The first and the last number of each length.
EDGES = [0, 0x7F, 0x80, 0x7FF, 0x800, 0xD7FF, 0xE000, 0xFFFF, 0x10000, 0x10FFFF]


def test_an_english_letter_is_its_own_byte():
    assert to_bytes(65) == b"A" and to_bytes(0) == b"\0" and to_bytes(127) == b"\x7f"
    assert to_codes(b"wf\n") == [119, 102, 10]


def test_two_three_and_four_bytes_by_hand():
    # 233 = 00011 101001, 8364 = 0010 000010 101100
    assert to_bytes(233) == bytes([0b110_00011, 0b10_101001])
    assert to_bytes(8364) == bytes([0b1110_0010, 0b10_000010, 0b10_101100])
    assert to_bytes(0x1F600) == bytes([0xF0, 0x9F, 0x98, 0x80])


def test_the_first_and_last_number_of_each_length():
    assert [len(to_bytes(c)) for c in EDGES] == [1, 1, 2, 2, 3, 3, 3, 3, 4, 4]
    for code in EDGES:
        assert to_bytes(code) == chr(code).encode()
        assert to_codes(to_bytes(code)) == [code]


def test_what_is_no_letter_cannot_be_written():
    for code in (-1, 0xD800, 0xDBFF, 0xDFFF, 0x110000, 2**32):
        with pytest.raises(ValueError):
            to_bytes(code)


def test_a_text_with_letters_of_all_lengths():
    text = "naïve café, 5 €, Ελλάδα, 漢字, 😀"
    assert to_codes(text.encode()) == [ord(c) for c in text]
    assert to_codes(b"") == []


@pytest.mark.parametrize(
    "wrong",
    ["a9", "61 80", "c3", "e2 82", "f0 9f 98", "c3 41", "e2 41 ac", "e2 82 c3"],
)
def test_letters_that_begin_or_end_wrongly(wrong):
    with pytest.raises(ValueError):
        to_codes(bytes.fromhex(wrong))


@pytest.mark.parametrize(
    "wrong", ["c0 80", "c0 af", "c1 bf", "e0 80 af", "f0 80 80 af"]
)
def test_a_longer_way_than_needed_is_refused(wrong):
    with pytest.raises(ValueError):
        to_codes(bytes.fromhex(wrong))


@pytest.mark.parametrize(
    "wrong", ["ed a0 80", "ed bf bf", "f4 90 80 80", "f8 88 80 80 80", "ff", "fe"]
)
def test_numbers_that_no_letter_has_are_refused(wrong):
    with pytest.raises(ValueError):
        to_codes(bytes.fromhex(wrong))


def test_random_bytes_are_judged_as_python_judges_them():
    rng = random.Random(0)
    good = 0
    pool = [
        0x41,
        0x7F,
        0x80,
        0x9F,
        0xA0,
        0xBF,
        0xC0,
        0xC2,
        0xDF,
        0xE0,
        0xED,
        0xF0,
        0xF4,
    ]
    for _ in range(20000):
        data = bytes(rng.choices(pool, k=rng.randint(1, 5)))
        try:
            want = [ord(c) for c in data.decode()]
            good += 1
        except UnicodeDecodeError:
            want = None
        try:
            got = to_codes(data)
        except ValueError:
            got = None
        assert got == want, data.hex(" ")
    assert good > 500
