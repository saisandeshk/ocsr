import pytest

from _load import load_solution

mod = load_solution(__file__)
Stack, Smashed = mod.Stack, mod.Smashed

GUARD = b"\x00\x11\x22\x33\x44\x55\x66\x77"
VARIABLES = [("flag", 4), ("name", 12), ("count", 8), ("line", 20)]


def test_the_variables_lie_below_the_return_address():
    s = Stack(100)
    assert s.call(0x1234, VARIABLES) == {
        "flag": 88,
        "name": 76,
        "count": 68,
        "line": 48,
    }
    assert s.read(92, 8) == b"\x34\x12\0\0\0\0\0\0"


def test_with_a_guard_the_arrays_come_first():
    s = Stack(100, GUARD)
    assert s.call(0x1234, VARIABLES) == {
        "name": 72,
        "line": 52,
        "flag": 48,
        "count": 40,
    }
    assert s.read(84, 16) == GUARD + b"\x34\x12\0\0\0\0\0\0"


def test_frames_come_and_go_in_order():
    for guard, room in ((None, 24), (GUARD, 32)):
        s = Stack(200, guard)
        first = s.call(1, [("a", 16)])
        second = s.call(2, [("a", 16)])
        assert first["a"] == 200 - room and second["a"] == first["a"] - room
        assert s.leave() == 2
        assert s.call(3, [("b", 16)])["b"] == second["a"]
        assert [s.leave(), s.leave()] == [3, 1]


def test_the_memory_is_not_wiped_between_calls():
    s = Stack(64)
    s.write(s.call(1, [("secret", 8)])["secret"], b"password")
    s.leave()
    assert s.read(s.call(2, [("fresh", 8)])["fresh"], 8) == b"password"


def test_what_fits_changes_nothing_else():
    for guard in (None, GUARD):
        s = Stack(100, guard)
        at = s.call(0x1234, VARIABLES)
        s.write(at["name"], b"x" * 12)
        s.write(at["line"], b"y" * 20)
        assert s.read(at["flag"], 4) == bytes(4) and s.read(at["name"], 12) == b"x" * 12
        assert s.leave() == 0x1234


def test_without_a_guard_the_neighbor_and_the_address_change():
    s = Stack(100)
    at = s.call(0x1234, VARIABLES)
    s.write(at["name"], b"x" * 12 + b"\x01")
    assert s.read(at["flag"], 4) == b"\x01\0\0\0"
    s.write(at["name"], b"x" * 16 + b"\x35")
    assert s.leave() == 0x1235


def test_a_changed_guard_stops_the_program():
    for i in range(8):
        s = Stack(100, GUARD)
        s.call(0x1234, VARIABLES)
        s.write(84 + i, b"\xff")
        with pytest.raises(Smashed):
            s.leave()


def test_the_numbers_cannot_be_reached_from_an_array():
    s = Stack(100, GUARD)
    at = s.call(0x1234, VARIABLES)
    s.write(at["line"], b"z" * (100 - at["line"]))
    assert s.read(at["flag"], 4) == bytes(4) and s.read(at["count"], 8) == bytes(8)
    with pytest.raises(Smashed):
        s.leave()


def test_a_write_behind_the_guard_is_not_noticed():
    s = Stack(100, GUARD)
    s.call(0x1234, VARIABLES)
    s.write(92, b"\x99")
    assert s.leave() == 0x1299


def test_a_long_write_is_found_when_the_caller_returns():
    s = Stack(200, GUARD)
    s.call(1, [("a", 16)])
    s.call(2, [("b", 16)])
    s.write(200 - 16, b"\xff" * 8)
    assert s.leave() == 2
    with pytest.raises(Smashed):
        s.leave()


def test_a_text_ends_at_its_first_zero():
    s = Stack(100)
    at = s.call(7, [("name", 12)])["name"]
    s.write(at, b"." * 12)
    s.copy_text(at, b"abc\0def")
    assert s.read(at, 12) == b"abc\0" + b"." * 8
    s.copy_text(at, b"")
    assert s.read(at, 4) == b"\0bc\0"
    s.copy_text(at, b"k" * 12)
    assert s.leave() == 0


def test_a_text_cannot_carry_the_guard():
    # Even somebody who knows it cannot write it as a part of a text.
    s = Stack(100, GUARD)
    at = s.call(7, [("name", 12)])["name"]
    s.copy_text(at, b"k" * 12 + GUARD + b"\x99")
    assert s.read(at + 12, 9) == GUARD + b"\x07" and s.leave() == 7
    s.call(7, [("name", 12)])
    s.copy_text(at, b"k" * 13 + GUARD[1:] + b"\x99")
    with pytest.raises(Smashed):
        s.leave()


def test_nothing_outside_of_the_memory_is_touched():
    s = Stack(32)
    for address, size in ((-1, 1), (-4, 8), (32, 1), (30, 3)):
        with pytest.raises(IndexError):
            s.write(address, b"x" * size)
        with pytest.raises(IndexError):
            s.read(address, size)
    with pytest.raises(IndexError):
        s.copy_text(30, b"ab")
    assert s.read(0, 32) == bytes(32)


def test_a_frame_that_does_not_fit_is_refused():
    s = Stack(40, GUARD)
    assert s.call(1, [("a", 4)]) == {"a": 20}
    with pytest.raises(MemoryError):
        s.call(2, [("b", 5)])
    assert s.read(0, 20) == bytes(20)
    assert s.call(2, [("b", 4)]) == {"b": 0} and [s.leave(), s.leave()] == [2, 1]
