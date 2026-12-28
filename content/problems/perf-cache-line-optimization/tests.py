import ctypes
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
layout, tight, lines_read = mod.layout, mod.tight, mod.lines_read

C = {1: ctypes.c_int8, 2: ctypes.c_int16, 4: ctypes.c_int32, 8: ctypes.c_double}


def as_in_c(fields):
    """What a C compiler makes of these fields."""
    struct = type(
        "Struct",
        (ctypes.Structure,),
        {"_fields_": [(name, C[size]) for name, size in fields]},
    )
    return {name: getattr(struct, name).offset for name, _ in fields}, ctypes.sizeof(
        struct
    )


def test_a_small_field_leaves_a_gap_before_a_large_one():
    assert layout([("flag", 1), ("x", 8)]) == ({"flag": 0, "x": 8}, 16)


def test_the_end_is_filled_up_for_the_next_struct():
    assert layout([("x", 8), ("flag", 1)]) == ({"x": 0, "flag": 8}, 16)
    assert layout([("a", 1), ("b", 1), ("c", 1)]) == ({"a": 0, "b": 1, "c": 2}, 3)


def test_a_field_can_stand_in_the_gap_of_another():
    assert layout([("a", 4), ("b", 1), ("c", 2), ("d", 8)]) == (
        {"a": 0, "b": 4, "c": 6, "d": 8},
        16,
    )


def test_random_structs_are_laid_out_as_in_c():
    rng = random.Random(0)
    for _ in range(300):
        fields = [(f"f{i}", rng.choice([1, 2, 4, 8])) for i in range(rng.randint(1, 9))]
        assert layout(fields) == as_in_c(fields)


def test_no_order_needs_less_than_the_tight_one():
    rng = random.Random(1)
    for _ in range(20):
        fields = [(f"f{i}", rng.choice([1, 2, 4, 8])) for i in range(6)]
        best = min(layout(list(p))[1] for p in itertools.permutations(fields))
        got = tight(fields)
        assert sorted(got) == sorted(fields) and layout(got)[1] == best


def test_equal_fields_keep_their_order():
    fields = [("d", 1), ("b", 4), ("c", 1), ("a", 4)]
    assert tight(fields) == [("b", 4), ("a", 4), ("d", 1), ("c", 1)]
    assert fields == [("d", 1), ("b", 4), ("c", 1), ("a", 4)]


def test_lines_that_hold_several_structs_count_once():
    assert lines_read(16, 4, 0) == 1 and lines_read(17, 4, 0) == 2
    assert lines_read(8, 24, 16) == 3 and lines_read(0, 24, 16) == 0


def test_large_structs_skip_lines():
    # Structs of 160 bytes: each field lies in a line of its own.
    assert lines_read(100, 160, 8) == 100
    assert lines_read(10, 24, 0, line=32) == 7
