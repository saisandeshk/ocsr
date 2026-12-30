import ctypes
import itertools
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
convert, common, apply = mod.convert, mod.common, mod.apply

C = {
    **{"char": ctypes.c_int8, "unsigned char": ctypes.c_uint8},
    **{"short": ctypes.c_int16, "unsigned short": ctypes.c_uint16},
    **{"int": ctypes.c_int32, "unsigned int": ctypes.c_uint32},
    **{"long": ctypes.c_int64, "unsigned long": ctypes.c_uint64},
}


def test_storing_in_an_unsigned_type_wraps_around():
    assert convert(300, "unsigned char") == 44 and convert(-1, "unsigned char") == 255
    assert convert(-1, "unsigned int") == 4294967295
    assert convert(2**64 + 5, "unsigned long") == 5


def test_the_highest_bit_makes_a_number_negative():
    assert convert(127, "char") == 127 and convert(128, "char") == -128
    assert convert(255, "char") == -1 and convert(-129, "char") == 127
    assert convert(3_000_000_000, "int") == -1294967296


def test_conversions_agree_with_real_memory():
    rng = random.Random(0)
    for kind, cell in C.items():
        for _ in range(100):
            value = rng.randrange(-(2**70), 2**70)
            assert convert(value, kind) == cell(value).value


def test_small_types_become_int():
    small = ["char", "unsigned char", "short", "unsigned short"]
    for a, b in itertools.product(small, [*small, "int"]):
        assert common(a, b) == common(b, a) == "int"


def test_the_whole_table_of_types_from_int_on():
    order = ["int", "unsigned int", "long", "unsigned long"]
    for a, b in itertools.product(order, repeat=2):
        assert common(a, b) == order[max(order.index(a), order.index(b))]
    assert common("unsigned char", "unsigned int") == "unsigned int"
    assert common("unsigned short", "long") == "long"


def test_minus_one_against_one():
    left = [(-1, "int"), (-1, "long"), (-1, "char"), (-1, "long")]
    right = [(1, k) for k in ("unsigned int", "unsigned int", "unsigned char")]
    right.append((1, "unsigned long"))
    got = [apply("<", a, b) for a, b in zip(left, right)]
    assert got == [(0, "int"), (1, "int"), (1, "int"), (0, "int")]
    assert apply("==", (-1, "int"), (2**32 - 1, "unsigned int")) == (1, "int")
    # Of equal numbers, none is less or greater.
    assert apply("<", (3, "int"), (3, "long")) == (0, "int")
    assert apply(">", (3, "int"), (3, "long")) == (0, "int")
    # The same bits, but both become int before they are compared.
    assert apply("==", (-1, "char"), (255, "unsigned char")) == (0, "int")


def test_an_unsigned_result_wraps_and_has_the_type():
    assert apply("-", (3, "unsigned int"), (5, "int")) == (4294967294, "unsigned int")
    assert apply("+", (2**64 - 1, "unsigned long"), (2, "int")) == (1, "unsigned long")
    assert apply("*", (65536, "unsigned int"), (65536, "int")) == (0, "unsigned int")


def test_a_signed_result_that_does_not_fit_is_undefined():
    big = (2**31 - 1, "int")
    for sign, a, b in [
        ("+", big, (1, "char")),
        ("-", (-(2**31), "int"), (1, "int")),
        ("*", (65535, "unsigned short"), (65535, "unsigned short")),
        ("/", (-(2**31), "int"), (-1, "int")),
    ]:
        with pytest.raises(OverflowError):
            apply(sign, a, b)
    assert apply("+", big, (1, "long")) == (2**31, "long")


def test_a_division_cuts_off_and_may_be_unsigned():
    assert apply("/", (-7, "int"), (2, "int")) == (-3, "int")
    assert apply("/", (-7, "short"), (-2, "long")) == (3, "long")
    assert apply("/", (-1, "int"), (2, "unsigned int")) == (2**31 - 1, "unsigned int")
    with pytest.raises(ZeroDivisionError):
        apply("/", (1, "int"), (0, "int"))
