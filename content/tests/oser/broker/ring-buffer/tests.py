import itertools
import os
import pathlib
import signal
import subprocess
import time

import pytest
from serving import Printer, Program, fail, run

numbers = itertools.count(1)


@pytest.fixture
def name():
    """A name that nothing else uses. It is gone after the test."""
    one = f"/ocsr-ring-{os.getpid()}-{next(numbers)}"
    yield one
    pathlib.Path("/dev/shm" + one).unlink(missing_ok=True)


def does(*args, says=""):
    """A run that should not have to wait."""
    what = " ".join(map(str, (args[0], *args[2:])))
    r = run(*args, why=f"{what} does not come to an end, though it has nothing to wait for.")
    if r.returncode != 0:
        fail(f"{what} ended with status {r.returncode}. On standard error: {r.stderr.decode(errors='replace')!r}")
    if r.stdout.decode(errors="replace").split("\n")[:-1] != (want := says.splitlines()):
        fail(f"{what} should print {want}, but it prints {r.stdout.decode(errors='replace').splitlines()}.")


def write(name, first, last):
    does("write", name, first, last, says="".join(f"wrote {i}\n" for i in range(first, last + 1)))


def read(name, first, last):
    """These events should be the next ones."""
    does("read", name, last - first + 1, says="".join(f"{i}\n" for i in range(first, last + 1)))


def test_events_come_out_in_the_order_they_went_in(name):
    does("make", name, 4)
    write(name, 1, 3)
    read(name, 1, 3)


def test_the_positions_stay_in_the_ring_between_the_runs(name):
    does("make", name, 4)
    write(name, 1, 2)
    read(name, 1, 1)
    write(name, 3, 4)
    read(name, 2, 3)
    read(name, 4, 4)


def test_the_ring_begins_again_at_its_first_slot(name):
    does("make", name, 3)
    for i in range(1, 16, 2):
        write(name, i, i + 1)
        read(name, i, i + 1)


def test_all_slots_can_be_full(name):
    does("make", name, 3)
    write(name, 1, 3)
    read(name, 1, 3)
    write(name, 4, 6)
    read(name, 4, 6)


def test_with_two_slots_the_third_event_waits_for_the_reader(name):
    does("make", name, 2)
    with Printer("write", name, 1, 3) as writer:
        writer.says("wrote 1", "wrote 2")
        writer.asleep()
        writer.silent(0.03, "Both slots are full, but the writer goes on")
        read(name, 1, 1)
        writer.says("wrote 3")
        writer.ends(0)
    read(name, 2, 3)


def test_the_reader_waits_for_an_event(name):
    does("make", name, 2)
    with Printer("read", name, 2) as reader:
        reader.asleep()
        reader.silent(0.03, "The ring is empty, but the reader prints something")
        write(name, 7, 7)
        reader.says("7")
        reader.asleep()
        reader.silent(0.03, "The ring is empty again, but the reader prints something")
        write(name, 8, 8)
        reader.says("8")
        reader.ends(0)


def test_a_ring_with_one_slot(name):
    does("make", name, 1)
    with Printer("write", name, 1, 3) as writer:
        for i in range(1, 4):
            writer.says(f"wrote {i}")
            if i < 3:
                writer.asleep()
                writer.silent(0.03, "The slot is full, but the writer goes on")
            read(name, i, i)
        writer.ends(0)


@pytest.mark.parametrize("who", ["reader", "writer"])
def test_a_program_that_waits_does_not_look_again_and_again(name, who):
    does("make", name, 1)
    if who == "writer":
        write(name, 1, 1)
    with Printer(*(["read", name, 1] if who == "reader" else ["write", name, 2, 2])) as p:
        p.asleep()
        before = p.pauses()[1]
        time.sleep(0.2)
        if (times := p.pauses()[1] - before) > 1:
            fail(f"While the {who} waits, it wakes up {times} times in 0.2 seconds.")


@pytest.mark.parametrize("slots", [1, 2, 7, 64])
def test_a_writer_and_a_reader_at_full_speed(name, slots):
    does("make", name, slots)
    with Program("write", name, 1, 5000, stdout=subprocess.DEVNULL) as writer:
        r = run("read", name, 5000, within=2, why="The writer and the reader do not come to an end with 5000 events.")
        writer.ends(0)
    got = list(map(int, r.stdout.split()))
    for i, event in enumerate(got, 1):
        if event != i:
            fail(f"In a ring of {slots}, event {i} comes out as {event}. The ones before it are right.")
    assert len(got) == 5000


def test_a_question_to_a_waiting_writer_changes_nothing(name):
    does("make", name, 2)
    with Printer("write", name, 1, 3) as writer:
        writer.says("wrote 1", "wrote 2")
        for _ in range(3):
            writer.asleep()
            writer.signal(signal.SIGUSR1)
            writer.says("waiting", when="After a SIGUSR1: ")
        writer.silent(0.03, "The slots are still full, but the writer goes on")
        read(name, 1, 1)
        writer.says("wrote 3")
        writer.ends(0)
    read(name, 2, 3)


def test_a_question_to_a_waiting_reader_changes_nothing(name):
    does("make", name, 2)
    with Printer("read", name, 1) as reader:
        for _ in range(3):
            reader.asleep()
            reader.signal(signal.SIGUSR1)
            reader.says("waiting", when="After a SIGUSR1: ")
        reader.silent(0.03, "The ring is still empty, but the reader goes on")
        write(name, 1, 1)
        reader.says("1")
        reader.ends(0)
    is_empty(name, 2)


def is_empty(name, slots):
    """All slots are free, and no event is ready."""
    with Printer("write", name, 101, 101 + slots) as writer:
        writer.says(*(f"wrote {i}" for i in range(101, 101 + slots)), when="The ring should be empty now. ")
        writer.asleep()
        writer.silent(0.03, f"There should be {slots} free slots, but there is one more")
        read(name, 101, 101)
        writer.says(f"wrote {101 + slots}")
    read(name, 102, 101 + slots)
    with Printer("read", name, 1) as reader:
        reader.asleep()
        reader.silent(0.03, "Every event was taken, but there is one more")


def test_a_writer_that_is_stopped_while_it_waits(name):
    does("make", name, 2)
    with Printer("write", name, 1, 3) as writer:
        writer.says("wrote 1", "wrote 2")
        writer.asleep()
        writer.signal(signal.SIGTERM)
        writer.ends(0)
    read(name, 1, 2)
    is_empty(name, 2)


def test_a_reader_that_is_stopped_while_it_waits(name):
    does("make", name, 2)
    with Printer("read", name, 1) as reader:
        reader.asleep()
        reader.signal(signal.SIGTERM)
        reader.ends(0)
    is_empty(name, 2)


def test_two_rings_have_nothing_in_common(name):
    other = name + "b"
    try:
        does("make", name, 2)
        does("make", other, 3)
        write(name, 1, 2)
        write(other, 11, 13)
        read(name, 1, 2)
        read(other, 11, 13)
    finally:
        pathlib.Path("/dev/shm" + other).unlink(missing_ok=True)


def test_make_leaves_a_ring_alone_that_is_there(name):
    does("make", name, 2)
    write(name, 1, 1)
    assert run("make", name, 5).returncode == 1
    read(name, 1, 1)
    is_empty(name, 2)


@pytest.mark.parametrize("slots", ["0", "-1", "1001", "4x", "x"])
def test_a_ring_with_a_bad_number_of_slots(name, slots):
    assert run("make", name, slots).returncode == 1
    if pathlib.Path("/dev/shm" + name).exists():
        fail(f"make was given {slots} slots, and there is a shared memory object now.")


def test_without_a_ring(name):
    assert run("write", name, 1, 1).returncode == 1
    assert run("read", name, 1).returncode == 1


def test_remove_takes_the_name_away(name):
    does("make", name, 2)
    if not pathlib.Path("/dev/shm" + name).exists():
        fail(f"After make there is no shared memory object {name}.")
    does("remove", name)
    if pathlib.Path("/dev/shm" + name).exists():
        fail("The ring was removed, but its shared memory object is still there.")
    does("make", name, 1)
