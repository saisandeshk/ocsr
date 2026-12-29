import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
digits, format_c = mod.digits, mod.format_c


def test_digits_in_several_bases():
    assert digits(0, 10) == "0" and digits(907, 10) == "907"
    assert digits(255, 16) == "ff" and digits(0xBEEF0, 16) == "beef0"
    assert digits(10, 2) == "1010" and digits(2**64 - 1, 10) == "18446744073709551615"


def test_one_pattern_of_bits_and_three_letters():
    assert format_c("%d %u %x", -1, -1, -1) == "-1 4294967295 ffffffff"
    assert format_c("%d %u %x", 42, 42, 42) == "42 42 2a"


def test_only_the_lowest_32_bits_count():
    assert format_c("%d", 3_000_000_000) == "-1294967296"
    assert format_c("%u %x", 2**32 + 7, 2**40 + 255) == "7 ff"
    assert format_c("%d %d", 2**31 - 1, 2**31) == "2147483647 -2147483648"


def test_an_l_takes_64_bits():
    assert format_c("%ld %lu", -1, -1) == "-1 18446744073709551615"
    assert format_c("%lx", -2) == "fffffffffffffffe"
    assert format_c("%ld %ld", 2**63 - 1, 2**63) == f"{2**63 - 1} {-(2**63)}"


def test_the_width_fills_up_and_never_cuts():
    assert format_c("|%5d|%-5d|%05d|", 42, 42, 42) == "|   42|42   |00042|"
    assert format_c("|%2d|%-2d|%02d|", 12345, 12345, 12345) == "|12345|12345|12345|"


def test_zeros_go_between_the_sign_and_the_digits():
    assert format_c("|%06d|%6d|%-6d|", -42, -42, -42) == "|-00042|   -42|-42   |"
    assert format_c("%+d %+d %+d", 7, 0, -7) == "+7 +0 -7"
    assert format_c("|%+05d|%0+5d|%+5d|", 7, 7, 7) == "|+0007|+0007|   +7|"


def test_a_minus_beats_a_zero():
    assert format_c("|%-05d|%0-5x|", 42, 42) == "|42   |2a   |"


def test_letters_and_texts_keep_to_the_width():
    assert format_c("|%c|%3c|%-3c|", 65, 66, 67) == "|A|  B|C  |"
    assert format_c("%c", 256 + 97) == "a"
    assert format_c("|%5s|%-5s|%s|", "ab", "ab", "") == "|   ab|ab   ||"


def test_a_precision_cuts_a_text():
    assert format_c("|%.2s|%5.2s|%-5.9s|%.0s|", "abc", "abc", "abc", "abc") == (
        "|ab|   ab|abc  ||"
    )


def test_a_percent_sign_and_text_around():
    assert format_c("100%% of %d%%\n", 5) == "100% of 5%\n"
    assert format_c("no conversion") == "no conversion"
    # What an argument brings along is no layout.
    assert format_c("%s %d", "%d", 1) == "%d 1"


@pytest.mark.parametrize("letter, base", [("u", 10), ("x", 16), ("d", 10)])
def test_random_numbers_are_read_back(letter, base):
    rng = random.Random(1)
    for _ in range(300):
        value = rng.randrange(-(2 ** rng.randint(1, 70)), 2 ** rng.randint(1, 70))
        for long, size in (("", 32), ("l", 64)):
            width = rng.randint(1, 25)
            text = format_c(f"%0{width}{long}{letter}", value)
            assert (int(text, base) - value) % 2**size == 0 and len(text) >= width
            low = -(2 ** (size - 1)) if letter == "d" else 0
            assert low <= int(text, base) < low + 2**size
