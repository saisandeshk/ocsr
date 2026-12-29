import itertools
import operator

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
flags, taken = mod.flags, mod.taken

ASKS = {"l": operator.lt, "le": operator.le, "g": operator.gt, "ge": operator.ge}
ASKS |= {"b": operator.lt, "be": operator.le, "a": operator.gt, "ae": operator.ge}


def codes(cf, zf, sf, of):
    return {"CF": cf, "ZF": zf, "SF": sf, "OF": of}


def test_sums_of_8_bits_by_hand():
    assert flags("add", 1, 2, 8) == (3, codes(0, 0, 0, 0))
    assert flags("add", 127, 1, 8) == (128, codes(0, 0, 1, 1))  # 127 + 1 = -128
    assert flags("add", 255, 1, 8) == (0, codes(1, 1, 0, 0))  # -1 + 1 = 0
    assert flags("add", 128, 128, 8) == (0, codes(1, 1, 0, 1))  # -128 - 128


def test_differences_of_8_bits_by_hand():
    assert flags("sub", 5, 5, 8) == (0, codes(0, 1, 0, 0))
    assert flags("sub", 3, 5, 8) == (254, codes(1, 0, 1, 0))
    assert flags("sub", 128, 1, 8) == (127, codes(0, 0, 0, 1))  # -128 - 1
    assert flags("sub", 0, 128, 8) == (128, codes(1, 0, 1, 1))  # 0 - -128


def test_an_and_has_neither_carry_nor_overflow():
    assert flags("and", 0b1100, 0b1010, 4) == (0b1000, codes(0, 0, 1, 0))
    assert flags("and", 0xF0, 0x0F, 8) == (0, codes(0, 1, 0, 0))
    assert list(flags("and", 1, 1)[1]) == ["CF", "ZF", "SF", "OF"]


def test_64_bits_are_the_usual_width():
    top = 2**64 - 1
    assert flags("add", top, 1) == (0, codes(1, 1, 0, 0))
    assert flags("sub", 2**63, 1) == (2**63 - 1, codes(0, 0, 0, 1))
    assert flags("sub", 0, 1) == (top, codes(1, 0, 1, 0))


def test_all_pairs_of_5_bits_against_wider_numbers():
    for a, b in itertools.product(range(32), repeat=2):
        sa, sb = (x - 32 if x > 15 else x for x in (a, b))
        for name, do in (("add", operator.add), ("sub", operator.sub)):
            result, got = flags(name, a, b, 5)
            assert result == do(a, b) & 31
            assert got["CF"] == (do(a, b) not in range(32))
            assert got["OF"] == (do(sa, sb) not in range(-16, 16))
            assert (got["ZF"], got["SF"]) == (result == 0, result > 15)


@pytest.mark.parametrize("w, kind", [(8, np.int8), (16, np.int16)])
def test_the_jumps_answer_what_they_are_asked(w, kind):
    numbers = [0, 1, 2, 5, 2 ** (w - 1) - 1, 2 ** (w - 1), 2 ** (w - 1) + 1, 2**w - 1]
    for a, b in itertools.product(numbers, repeat=2):
        got = flags("sub", a, b, w)[1]
        signed = np.array([a, b], dtype=f"u{w // 8}").astype(kind).tolist()
        for jump in ("l", "le", "g", "ge"):
            assert taken("j" + jump, got) == ASKS[jump](*signed), (jump, a, b)
        for jump in ("b", "be", "a", "ae"):
            assert taken("j" + jump, got) == ASKS[jump](a, b), (jump, a, b)
        assert taken("je", got) == (a == b) and taken("jne", got) == (a != b)


def test_a_test_with_itself_asks_for_zero_and_sign():
    for x in (0, 1, 2**63):
        got = flags("and", x, x)[1]
        assert taken("je", got) == (x == 0) and taken("js", got) == (x == 2**63)
        assert taken("jns", got) == (x != 2**63) and taken("jg", got) == (x == 1)


def test_each_jump_and_its_opposite_for_all_16_states():
    pairs = [("je", "jne"), ("jl", "jge"), ("jle", "jg"), ("jb", "jae"), ("jbe", "ja")]
    for state in itertools.product((0, 1), repeat=4):
        got = codes(*state)
        for one, other in [*pairs, ("js", "jns")]:
            assert taken(one, got) is (not taken(other, got))
        assert taken("jl", got) is (got["SF"] != got["OF"])
        assert taken("jbe", got) is bool(got["CF"] or got["ZF"])
    with pytest.raises(ValueError):
        taken("jx", codes(0, 0, 0, 0))
