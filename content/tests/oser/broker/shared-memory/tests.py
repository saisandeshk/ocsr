import itertools
import os
import pathlib
import signal

import pytest
from serving import fail, run

numbers = itertools.count(1)


@pytest.fixture
def name():
    """A name that nothing else uses. It is gone after the test."""
    one = f"/ocsr-record-{os.getpid()}-{next(numbers)}"
    yield one
    region(one).unlink(missing_ok=True)


other = name


def region(name):
    return pathlib.Path("/dev/shm" + name)  # where Linux shows the shared memory objects


def ended(r):
    how = f"ended by {signal.Signals(-r.returncode).name}" if r.returncode < 0 else f"ended with status {r.returncode}"
    return how + (f" and printed {r.stdout.decode(errors='replace')!r}" if r.stdout else "")


def write(name, revision, status):
    r = run("write", name, revision, status)
    if r.returncode != 0:
        fail(f"write {name} {revision} {status!r} {ended(r)}. On standard error: {r.stderr.decode(errors='replace')!r}")


def shows(name, line):
    r = run("read", name)
    if (r.returncode, r.stdout) != (0, line.encode() + b"\n"):
        fail(f"read should print {line!r} and end with status 0, but it {ended(r)}.")


def refuses(what, *args):
    r = run(*args)
    if (r.returncode, r.stdout) != (1, b""):
        fail(f"{what}: {args[0]} should end with status 1 and print nothing, but it {ended(r)}.")
    if not r.stderr:
        fail(f"{what}: {args[0]} should say on standard error what is wrong.")


def test_the_reader_finds_the_record_after_the_writer_has_ended(name):
    write(name, 3, "ready")
    shows(name, "revision 3, status ready")


def test_the_record_lies_in_a_shared_memory_object_with_this_name(name):
    write(name, 3, "ready")
    if not region(name).exists():
        fail(f"After write there is no shared memory object {name}.")


def test_reading_leaves_the_record_where_it_is(name):
    write(name, 8, "waiting")
    shows(name, "revision 8, status waiting")
    shows(name, "revision 8, status waiting")


def test_a_second_write_replaces_the_record(name):
    write(name, 1, "red")
    write(name, 2, "blue")
    shows(name, "revision 2, status blue")


def test_nothing_is_left_of_a_longer_status(name):
    write(name, 1000000000, "copying the large files")
    write(name, 2, "done")
    shows(name, "revision 2, status done")


def test_two_names_are_two_records(name, other):
    write(name, 1, "first")
    write(other, 2, "second")
    shows(name, "revision 1, status first")
    shows(other, "revision 2, status second")


def test_a_status_of_31_bytes(name):
    write(name, 5, "a status that is 31 bytes long.")
    shows(name, "revision 5, status a status that is 31 bytes long.")


@pytest.mark.parametrize("length", [32, 33, 5000])
def test_a_longer_status_is_refused_and_changes_nothing(name, length):
    write(name, 1, "old")
    refuses(f"A status of {length} bytes", "write", name, 2, "x" * length)
    shows(name, "revision 1, status old")


@pytest.mark.parametrize("revision", ["0", "-1", "1000000001", "4294967297", "3x", "x", ""])
def test_a_bad_revision_is_refused_and_changes_nothing(name, revision):
    write(name, 1, "old")
    refuses(f"The revision {revision!r}", "write", name, revision, "new")
    shows(name, "revision 1, status old")


def test_a_refused_write_creates_nothing(name):
    refuses("The revision 0", "write", name, 0, "ready")
    if region(name).exists():
        fail(f"The write was refused, but now there is a shared memory object {name}.")


def test_a_reader_may_have_no_right_to_write(name):
    write(name, 3, "ready")
    region(name).chmod(0o400)
    shows(name, "revision 3, status ready")


def test_there_is_no_object_with_this_name(name):
    refuses("There is no object with this name", "read", name)
    if region(name).exists():
        fail(f"There was no shared memory object {name}, and read has created one.")


@pytest.mark.parametrize("size", [0, 3])
def test_an_object_that_is_too_short_for_a_record(name, size):
    region(name).write_bytes(bytes(size))
    refuses(f"The object has {size} bytes", "read", name)


@pytest.mark.parametrize("byte", [0x00, 0xFF], ids=["zero", "0xff"])
def test_an_object_in_which_no_writer_was(name, other, byte):
    write(other, 3, "ready")
    size = region(other).stat().st_size  # as large as yours
    region(name).write_bytes(bytes([byte]) * size)
    refuses(f"The object is full of {byte:#04x} bytes", "read", name)


def test_a_write_makes_a_short_object_long_enough(name):
    region(name).write_bytes(b"abc")
    write(name, 3, "ready")
    shows(name, "revision 3, status ready")


def test_remove_takes_the_name_away(name):
    write(name, 3, "ready")
    r = run("remove", name)
    if r.returncode != 0:
        fail(f"remove {ended(r)}.")
    if region(name).exists():
        fail(f"After remove there is still a shared memory object {name}.")
    refuses("The name was removed", "read", name)
    refuses("The name was removed", "remove", name)
