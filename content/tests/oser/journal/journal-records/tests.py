import os
import resource

import pytest
from disk import CAN_WATCH, watched
from serving import fail, run

HEADER = 16


@pytest.fixture
def path(tmp_path):
    return tmp_path / "colors.log"


def append(path, *values):
    r = run("append", path, *map(os.fsdecode, values))
    if r.returncode:
        fail(f"append ended with status {r.returncode}: {r.stderr.decode(errors='replace')}")


def lines(*values):
    """What list should print for these values."""
    out, at = b"", 0
    for number, value in enumerate(values, 1):
        out += b'%d %d "%s"\n' % (at, number, value)
        at += HEADER + len(value)
    return out


def little_memory():
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))


def listed(path, *values):
    """The journal is right and has these values."""
    r = run("list", path)
    assert r.stdout == lines(*values)
    if r.returncode:
        fail(f"list ended with status {r.returncode}, but the journal is right: {r.stderr.decode(errors='replace')}")


def stops(path, bytes_, what, *before):
    """With these bytes in the journal, list prints the values before the damage and ends with status 1."""
    path.write_bytes(bytes_)
    r = run("list", path, preexec_fn=little_memory)
    if r.returncode < 0:
        fail(f"{what}: list was stopped by signal {-r.returncode}. It should end with status 1.")
    if r.stdout != lines(*before):
        fail(f"{what}: list should print {lines(*before)}, but it prints {r.stdout[:300]}.")
    if r.returncode != 1:
        fail(f"{what}: list ended with status {r.returncode} instead of 1.")


def test_a_record_begins_where_the_one_before_ends(path):
    append(path, b"red", b"blue", b"green")
    listed(path, b"red", b"blue", b"green")
    assert path.stat().st_size == 3 * HEADER + 12


def test_an_empty_value_is_a_record(path):
    append(path, b"", b"a", b"")
    listed(path, b"", b"a", b"")


def test_values_of_any_length(path):
    values = [b"x" * n for n in (1, 255, 256, 257, 65535, 65536, 100000)] + [b"end"]
    append(path, *values)
    listed(path, *values)


def test_the_value_is_kept_byte_for_byte(path):
    values = [b'a "b" c', b" \t ", b"two\nlines", bytes(range(1, 256))]
    append(path, *values)
    listed(path, *values)


def test_the_next_run_goes_on_with_the_numbers(path):
    append(path, b"red")
    append(path, b"blue", b"green")
    append(path, b"white")
    listed(path, b"red", b"blue", b"green", b"white")


def test_what_is_in_the_journal_stays_as_it_is(path):
    append(path, b"red", b"blue")
    before = path.read_bytes()
    append(path, b"green")
    assert path.read_bytes().startswith(before)


def test_an_empty_journal_has_no_records(path):
    path.touch()
    listed(path)


def test_a_file_that_cannot_be_read(path):
    r = run("list", path)
    assert (r.returncode, r.stdout) == (1, b"")
    r = run("append", path / "below" / "nothing", "red")
    assert r.returncode == 1


def test_any_changed_bit_in_a_header(path):
    append(path, b"red", b"blue", b"green")
    good = path.read_bytes()
    for at in range(19, 19 + HEADER):
        for bit in range(8):
            bad = bytearray(good)
            bad[at] ^= 1 << bit
            stops(path, bad, f"Bit {bit} of byte {at - 19} in the header of the second record is changed", b"red")


def test_any_changed_byte_of_a_value(path):
    append(path, b"red", b"blue", b"green")
    good = path.read_bytes()
    for at in range(19 + HEADER, 19 + HEADER + 4):
        stops(path, good[:at] + bytes([good[at] ^ 0x20]) + good[at + 1 :], f"Byte {at - 19 - HEADER} of the value blue is changed", b"red")


def test_two_bytes_that_changed_places(path):
    append(path, b"red", b"blue", b"green")
    good = path.read_bytes()
    stops(path, good.replace(b"blue", b"bleu"), "The journal has bleu instead of blue", b"red")


def test_a_record_that_was_cut(path):
    append(path, b"red", b"blue")
    good = path.read_bytes()
    for size in range(20, len(good)):
        stops(path, good[:size], f"The second record has {size - 19} of its 20 bytes", b"red")
    path.write_bytes(good[:19])
    listed(path, b"red")


def test_zeros_are_not_a_record(path):
    append(path, b"red")
    good = path.read_bytes()
    for n in (1, 16, 32, 4096):
        stops(path, good + bytes(n), f"Behind the first record there are {n} zeros", b"red")


if CAN_WATCH:

    def test_a_write_may_take_only_some_of_the_bytes(path):
        r, _ = watched("append", path, "red", "blue" * 100, mode="short")
        assert r.returncode == 0
        listed(path, b"red", b"blue" * 100)

    def test_a_full_disk_is_told(path):
        append(path, b"red")
        r, _ = watched("append", path, "blue", mode="write")
        if r.returncode != 1:
            fail(f"The disk is full, but append ended with status {r.returncode} instead of 1.")
