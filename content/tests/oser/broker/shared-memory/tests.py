import os
import pathlib
import signal

import pytest

from serving import fail, run

MEMORY = pathlib.Path("/dev/shm")


@pytest.fixture
def name():
    """A name that nobody else uses. Whatever is left behind it goes in the end."""
    name = f"ocsr-test-{os.getpid()}"
    yield "/" + name
    for left in MEMORY.glob(name + "*"):
        left.unlink()


def there(name):
    return (MEMORY / name[1:]).exists()


def write(name, revision, status):
    r = run("write", name, revision, status)
    assert (r.returncode, r.stderr) == (0, b"")


def read(name):
    r = run("read", name)
    assert (r.returncode, r.stderr) == (0, b"")
    return r.stdout.decode()


def refused(*args):
    r = run(*args)
    if r.returncode < 0:
        fail(f"Your program was stopped by {signal.Signals(-r.returncode).name}.")
    assert r.returncode == 1
    assert r.stdout == b""
    assert r.stderr != b"", "nothing was said on standard error"


def test_the_reader_finds_what_the_writer_left(name):
    write(name, 3, "ready")
    assert read(name) == "revision 3, status ready\n"


def test_the_record_lies_in_an_object_with_this_name(name):
    write(name, 3, "ready")
    assert there(name)
    assert (MEMORY / name[1:]).stat().st_size > 0


def test_after_reading_the_name_is_gone(name):
    write(name, 3, "ready")
    read(name)
    assert not there(name)
    refused("read", name)


def test_a_name_can_be_used_again(name):
    for revision in (1, 2, 3):
        write(name, revision, "ready")
        assert read(name) == f"revision {revision}, status ready\n"


def test_a_new_record_takes_the_place_of_the_old_one(name):
    write(name, 3, "waiting for the others")
    write(name, 4, "ok")
    assert read(name) == "revision 4, status ok\n"


def test_two_names_do_not_mix(name):
    other = name + "-other"
    write(name, 1, "one")
    write(other, 2, "two")
    assert read(name) == "revision 1, status one\n"
    assert there(other)
    assert read(other) == "revision 2, status two\n"


def test_the_smallest_and_the_largest_record(name):
    write(name, 0, "x")
    assert read(name) == "revision 0, status x\n"
    write(name, 4294967295, "s" * 31)
    assert read(name) == f"revision 4294967295, status {'s' * 31}\n"


def test_a_status_that_is_too_long_is_refused(name):
    for length in (32, 33, 5000):
        refused("write", name, 3, "s" * length)
        assert not there(name)


def test_a_status_that_is_refused_leaves_the_old_record(name):
    write(name, 3, "ready")
    refused("write", name, 4, "s" * 32)
    assert read(name) == "revision 3, status ready\n"


def test_an_object_that_does_not_exist(name):
    refused("read", name)


def test_an_object_that_is_too_small(name):
    for size in (0, 3):
        (MEMORY / name[1:]).write_bytes(b"\1" * size)
        refused("read", name)
