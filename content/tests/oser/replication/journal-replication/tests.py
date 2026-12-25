import random
import struct
import subprocess
import time

import pytest
from serving import Listener, Output, Program, SlowDisk, connect, fail, free_port, until


def message(number, text=b""):
    return struct.pack(">IQ", 8 + len(text), number) + text


def next_message(line):
    """The number and the text of the next message that your program sends."""
    length = struct.unpack(">I", line.receive(4))[0]
    if not 8 <= length <= 1008:
        fail(f"A message of your program begins with a length of {length}. It must be from 8 to 1008.")
    body = line.receive(length)
    return struct.unpack(">Q", body[:8])[0], body[8:]


def lines(*records):
    return b"".join(r + b"\n" for r in records)


@pytest.fixture
def first(tmp_path):
    return tmp_path / "first"


@pytest.fixture
def second(tmp_path):
    return tmp_path / "second"


class Primary(Program):
    """Your primary."""

    def __init__(self, port, journal, **more):
        super().__init__("primary", port, journal, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0, **more)
        self.said = Output(self.p.stdout)
        self.port = port
        self.opens(port)

    def take(self, *records):
        self.p.stdin.write(lines(*records))


class Follower(Program):
    """Your follower."""

    def __init__(self, port, journal, **more):
        super().__init__("follower", port, journal, stdin=subprocess.DEVNULL, **more)


class OurFollower:
    """Takes the place of your follower."""

    def __init__(self, port, has, **more):
        self.line = connect(port, **more)
        self.say(has)

    def say(self, number):
        self.line.send(message(number))

    def expect(self, number, text):
        got = next_message(self.line)
        assert got == (number, text), "came from your primary"
        self.say(number)


def until_it_has(line, number):
    """Reads what your follower says until it confirms this number. It may say a smaller one before."""
    while (said := next_message(line)) != (number, b""):
        assert said[1] == b"" and said[0] < number, f"came from your follower, which has {number} records"


# The follower. The test is the primary.


def test_a_follower_with_an_empty_journal_says_zero(second):
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        assert line.receive(12) == bytes([0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0])


def test_the_follower_stores_a_record_and_confirms_it(second):
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        until_it_has(line, 0)
        line.send(message(1, b"put a 1"))
        until_it_has(line, 1)
        assert second.read_bytes() == b"put a 1\n"
        line.send(message(2, b"put b 2") + message(3, b"") + message(4, b"delete a"))
        until_it_has(line, 4)
        assert second.read_bytes() == b"put a 1\nput b 2\n\ndelete a\n"


def test_a_follower_that_has_40_says_40(second):
    second.write_bytes(lines(*(b"record %d" % n for n in range(1, 41))))
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        assert next_message(line) == (40, b"")
        line.send(message(41, b"record 41"))
        until_it_has(line, 41)
        assert second.read_bytes() == lines(*(b"record %d" % n for n in range(1, 42)))


def test_a_second_copy_is_confirmed_but_not_stored(second):
    second.write_bytes(b"one\n")
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        until_it_has(line, 1)
        line.send(message(2, b"two"))
        until_it_has(line, 2)
        line.send(message(2, b"two"))
        assert next_message(line) == (2, b""), "came for the second copy of record 2"
        line.send(message(1, b"one"))
        assert next_message(line) == (2, b""), "came for the second copy of record 1"
        assert second.read_bytes() == b"one\ntwo\n"


def test_after_a_gap_nothing_is_stored(second):
    second.write_bytes(b"one\n")
    with Listener() as us, Follower(us.port, second):
        with us.accept() as line:
            until_it_has(line, 1)
            line.send(message(3, b"three"))
            assert line.rest() == b"", "came although record 2 is missing"
        with us.accept() as line:
            assert next_message(line) == (1, b"")
            line.send(message(2, b"two"))
            until_it_has(line, 2)
        assert second.read_bytes() == b"one\ntwo\n"


def test_a_record_that_comes_in_pieces_is_one_record(second):
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        until_it_has(line, 0)
        line.send_slowly(message(1, b"in pieces"))
        until_it_has(line, 1)
        long = b"0123456789" * 100
        line.send(message(2, long)[:700])
        time.sleep(0.01)
        line.send(message(2, long)[700:] + message(3, b"three"))
        until_it_has(line, 3)
        assert second.read_bytes() == lines(b"in pieces", long, b"three")


def test_half_a_message_is_not_a_record(second):
    with Listener() as us, Follower(us.port, second):
        with us.accept() as line:
            until_it_has(line, 0)
            line.send(message(1, b"put a 1")[:-2])
        with us.accept() as line:
            assert next_message(line) == (0, b"")
            line.send(message(1, b"put a 1"))
            until_it_has(line, 1)
        assert second.read_bytes() == b"put a 1\n"


def test_the_follower_forgets_a_record_that_was_cut_off_in_its_journal(second):
    second.write_bytes(b"one\ntwo, but not all of")
    with Listener() as us, Follower(us.port, second), us.accept() as line:
        assert next_message(line) == (1, b"")
        line.send(message(2, b"2"))
        until_it_has(line, 2)
        assert second.read_bytes() == b"one\n2\n"


def test_what_the_follower_confirms_is_stored(tmp_path, second):
    disk = SlowDisk(tmp_path)
    with Listener() as us, Follower(us.port, second, env=disk.env), us.accept() as line:
        until_it_has(line, 0)
        for n in range(1, 4):
            line.send(message(n, b"record"))
            until_it_has(line, n)
            there, saved = second.read_bytes(), disk.saved(second)
            assert there == b"record\n" * n, f"was in the journal when record {n} was confirmed"
            assert saved == there, f"was saved with fsync or fdatasync when record {n} was confirmed"


def test_the_follower_waits_for_a_primary_that_is_not_there_yet(second):
    port = free_port()
    with Follower(port, second) as f:
        assert f.busy(0.3) < 0.5, "of the time your follower is busy while there is no primary"
        with Listener(port=port) as us, us.accept() as line:
            assert next_message(line) == (0, b"")


def test_the_follower_waits_a_moment_before_it_tries_again(second):
    with Listener() as us, Follower(us.port, second):
        us.accept().s.close()
        first = time.monotonic()
        for _ in range(4):
            us.accept().s.close()
        assert time.monotonic() - first > 0.2, "seconds passed until your follower had connected four more times"


# The primary. The test is the follower.


def test_the_primary_stores_every_line_as_a_record(first):
    with Primary(free_port(), first) as p:
        p.take(b"put a 1", b"put b 2")
        until(lambda: first.exists() and first.read_bytes() == b"put a 1\nput b 2\n", "The journal of the primary is not the two lines of its input.")


def test_a_new_follower_gets_every_record_in_order(first):
    with Primary(free_port(), first) as p:
        p.take(b"put a 1", b"", b"delete a")
        f = OurFollower(p.port, has=0)
        f.expect(1, b"put a 1")
        f.expect(2, b"")
        f.expect(3, b"delete a")


def test_a_follower_that_has_40_gets_41_next(first):
    first.write_bytes(lines(*(b"record %d" % n for n in range(1, 43))))
    with Primary(free_port(), first) as p:
        f = OurFollower(p.port, has=40)
        f.expect(41, b"record 41")
        f.expect(42, b"record 42")
        assert f.line.is_silent()


def test_a_new_record_goes_out_as_it_comes(first):
    with Primary(free_port(), first) as p:
        f = OurFollower(p.port, has=0)
        for n in range(1, 6):
            assert f.line.is_silent(0.01)
            p.take(b"record %d" % n)
            f.expect(n, b"record %d" % n)


def test_nothing_is_sent_before_the_follower_has_spoken(first):
    first.write_bytes(b"one\ntwo\n")
    with Primary(free_port(), first) as p, connect(p.port) as line:
        line.send(message(1)[:-1])
        assert line.is_silent()
        line.send(message(1)[-1:])
        assert next_message(line) == (2, b"two")


def test_the_primary_prints_what_is_confirmed_and_not_what_is_sent(first):
    with Primary(free_port(), first) as p:
        p.take(b"one", b"two")
        with connect(p.port) as line:
            line.send(message(0))
            assert next_message(line) == (1, b"one")
            assert p.said.is_silent()
            line.send(message(1))
            assert p.said.line() == "1"
            assert next_message(line) == (2, b"two")
            line.send(message(2))
            assert p.said.line() == "2"


def test_a_record_without_a_confirmation_comes_again(first):
    with Primary(free_port(), first) as p:
        p.take(b"one", b"two")
        with connect(p.port) as line:
            line.send(message(0))
            assert next_message(line) == (1, b"one")
            line.send(message(1))
            assert next_message(line) == (2, b"two")
        f = OurFollower(p.port, has=1)
        f.expect(2, b"two")
        assert [p.said.line(), p.said.line()] == ["1", "2"]


def test_the_primary_goes_on_counting_after_a_restart(first):
    port = free_port()
    with Primary(port, first) as p:
        p.take(b"one", b"two")
        f = OurFollower(port, has=0)
        f.expect(1, b"one")
        f.expect(2, b"two")
    with Primary(port, first) as p:
        p.take(b"three")
        f = OurFollower(port, has=2)
        f.expect(3, b"three")
        assert [p.said.line(), p.said.line()] == ["2", "3"]


def test_the_primary_forgets_a_record_that_was_cut_off_in_its_journal(first):
    first.write_bytes(b"one\ntwo, but not all of")
    with Primary(free_port(), first) as p:
        p.take(b"2")
        f = OurFollower(p.port, has=0)
        f.expect(1, b"one")
        f.expect(2, b"2")
        assert first.read_bytes() == b"one\n2\n"


def test_what_the_primary_sends_is_stored(tmp_path, first):
    disk = SlowDisk(tmp_path)
    with Primary(free_port(), first, env=disk.env) as p:
        f = OurFollower(p.port, has=0)
        for n in range(1, 4):
            p.take(b"record")
            f.expect(n, b"record")
            there, saved = first.read_bytes(), disk.saved(first)
            assert there == b"record\n" * n, f"was in the journal when record {n} was sent"
            assert saved == there, f"was saved with fsync or fdatasync when record {n} was sent"


def test_half_a_line_is_not_a_record_yet(first):
    with Primary(free_port(), first) as p:
        f = OurFollower(p.port, has=0)
        p.p.stdin.write(b"put a")
        assert f.line.is_silent()
        p.p.stdin.write(b" 1\n")
        f.expect(1, b"put a 1")


def test_a_primary_whose_input_has_ended_serves_on(first):
    with Primary(free_port(), first) as p:
        p.take(b"one")
        p.p.stdin.close()
        time.sleep(0.05)
        assert p.busy(0.1) < 0.5, "of the time your primary is busy after the end of its input"
        OurFollower(p.port, has=0).expect(1, b"one")
        OurFollower(p.port, has=0).expect(1, b"one")


def test_a_new_connection_takes_the_place_of_a_dead_one(first):
    with Primary(free_port(), first) as p:
        p.take(b"one")
        dead = OurFollower(p.port, has=0)
        dead.expect(1, b"one")
        f = OurFollower(p.port, has=1)
        p.take(b"two")
        f.expect(2, b"two")


def test_a_follower_with_more_records_than_the_primary_is_turned_away(first):
    first.write_bytes(b"one\n")
    with Primary(free_port(), first, stderr=subprocess.PIPE) as p:
        f = OurFollower(p.port, has=2)
        assert f.line.rest() == b"", "came for a follower that has records from elsewhere"
        assert Output(p.p.stderr).line()
        p.take(b"two")
        OurFollower(p.port, has=1).expect(2, b"two")


def test_a_follower_that_does_not_read_holds_nothing_up(first):
    old = lines(*[b"x" * 999] * 20000)
    first.write_bytes(old)
    with Primary(free_port(), first) as p:
        f = OurFollower(p.port, has=0, room=4096)
        assert next_message(f.line) == (1, b"x" * 999)
        time.sleep(0.05)
        p.take(b"new")
        until(lambda: first.stat().st_size == len(old) + 4, "A record is not stored while the follower does not read.")


# Both are yours.


def test_both_journals_become_the_same(first, second):
    port = free_port()
    records = [b"record %d " % n + b"x" * 980 for n in range(1, 221)]
    first.write_bytes(lines(*records[:200]))
    with Follower(port, second), Primary(port, first) as p:
        p.take(*records[200:])
        until(lambda: second.exists() and second.read_bytes().count(b"\n") == 220, "The follower does not get all 220 records.")
        assert first.read_bytes() == lines(*records)
        assert second.read_bytes() == lines(*records)


def test_whoever_is_killed_no_record_is_lost_or_there_twice(first, second):
    dice, port, count = random.Random(7), free_port(), 0
    for _ in range(8):
        with Primary(port, first) as p:
            for _ in range(3):
                with Follower(port, second):
                    for _ in range(5):
                        count += 1
                        p.take(b"record %d" % count)
                        time.sleep(dice.random() * 0.01)
            until(lambda: first.read_bytes().count(b"\n") == count, f"The primary has not stored {count} records.")
    with Primary(port, first), Follower(port, second):
        until(lambda: second.exists() and second.read_bytes().count(b"\n") >= count, "The follower does not get all records.")
        assert first.read_bytes() == lines(*(b"record %d" % n for n in range(1, count + 1)))
        assert second.read_bytes() == first.read_bytes()
