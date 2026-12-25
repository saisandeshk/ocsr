import subprocess
import time

import pytest
from serving import Mailbox, Program, fail, free_port, preload, run
from serving import socket


class Lab:
    """A sender, your relay and a receiver."""

    def __init__(self, *instructions, **more):
        self.sender, self.receiver, port = Mailbox(), Mailbox(), free_port(socket.SOCK_DGRAM)
        self.port = port
        self.relay = Program(port, self.receiver.port, *instructions, **more)

    def __enter__(self):
        self.relay.opens(self.port, "udp")
        return self

    def __exit__(self, *_):
        self.relay.__exit__()
        self.sender.s.close()
        self.receiver.s.close()

    def send(self, *datagrams):
        for data in datagrams:
            self.sender.send(data.encode() if isinstance(data, str) else data, self.port)

    def arrives(self, n):
        """The next n datagrams that reach the receiver, as one line."""
        got = []
        for _ in range(n):
            got.append(self.receiver.receive(f"Only this reached the receiver: {' '.join(got) or 'nothing'}")[0].decode())
        return " ".join(got)

    def nothing_more(self):
        if not self.receiver.is_empty():
            fail(f"This came too much: {self.receiver.receive()[0]!r}")


def test_without_instructions_everything_passes():
    with Lab() as lab:
        lab.send("1", "2", "3")
        assert lab.arrives(3) == "1 2 3"
        lab.nothing_more()


def test_what_passes_is_unchanged():
    with Lab() as lab:
        for data in (b"\0\1\0\xff", b"", bytes(range(256)) * 8):
            lab.send(data)
            assert lab.receiver.receive()[0] == data


def test_a_dropped_one_does_not_arrive():
    with Lab("drop=2") as lab:
        lab.send("1", "2", "3")
        assert lab.arrives(2) == "1 3"
        lab.nothing_more()


def test_a_copied_one_arrives_twice():
    with Lab("copy=1", "copy=3") as lab:
        lab.send("1", "2", "3")
        assert lab.arrives(5) == "1 1 2 3 3"
        lab.nothing_more()


def test_the_run_of_the_exercise_twice():
    for _ in range(2):
        with Lab("drop=2", "hold=3,4", "copy=5") as lab:
            lab.send("1", "2", "3", "4", "5")
            assert lab.arrives(5) == "1 4 3 5 5"
            lab.nothing_more()


def test_a_held_one_waits_for_the_other_as_long_as_it_takes():
    with Lab("hold=1,3") as lab:
        lab.send("1", "2")
        assert lab.arrives(1) == "2"
        lab.nothing_more()
        lab.send("3")
        assert lab.arrives(2) == "3 1"


def test_a_delayed_one_does_not_keep_the_others():
    with Lab("delay=1,150") as lab:
        began = time.monotonic()
        lab.send("1", "2", "3")
        assert lab.arrives(3) == "2 3 1"
        assert time.monotonic() - began > 0.145, "the delayed datagram came too early"


def test_a_delayed_one_goes_on_although_nothing_else_comes():
    with Lab("delay=1,50") as lab:
        lab.send("1")
        assert lab.arrives(1) == "1"


def test_the_shortest_delay_is_over_first():
    with Lab("delay=1,240", "delay=2,80", "delay=3,160") as lab:
        lab.send("1", "2", "3", "4")
        assert lab.arrives(4) == "4 2 3 1"


def test_replies_find_the_sender():
    with Lab() as lab:
        lab.send("question")
        _, port = lab.receiver.receive()
        lab.receiver.send(b"reply", port)
        assert lab.sender.receive("The reply did not reach the sender.") == (b"reply", lab.port)


def test_replies_have_their_own_numbers_and_instructions():
    with Lab("drop=2", "reply-drop=1", "reply-copy=2") as lab:
        lab.send("1", "2", "3")
        assert lab.arrives(1) == "1"
        data, port = lab.receiver.receive()
        assert data == b"3"
        for reply in (b"a", b"b", b"c"):
            lab.receiver.send(reply, port)
        got = [lab.sender.receive("Not all replies reached the sender.")[0] for _ in range(3)]
        assert got == [b"b", b"b", b"c"]


def test_it_goes_on_when_nobody_waits_at_the_other_port():
    with Lab() as lab:
        port = lab.receiver.port
        lab.receiver.s.close()
        for _ in range(3):
            lab.send("lost")
            time.sleep(0.01)
        lab.receiver.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        lab.receiver.s.bind(("127.0.0.1", port))
        lab.send("found")
        assert lab.arrives(1) == "found"


def test_no_more_than_64_wait():
    with Lab(*(f"delay={i},300" for i in range(1, 71))) as lab:
        for i in range(1, 72):
            lab.send(str(i))
        assert lab.arrives(1) == "71"
        assert lab.arrives(64) == " ".join(map(str, range(1, 65)))
        lab.nothing_more()


def test_it_sleeps_while_one_waits():
    with Lab("hold=1,9", "delay=2,2000") as lab:
        lab.send("1", "2")
        time.sleep(0.05)
        assert lab.relay.busy(0.3) < 0.5, "the relay keeps a processor busy with waiting"


def test_a_clock_that_is_set_back_changes_nothing():
    # The clock on the wall loses an hour each time it is looked at.
    env = preload("wall", """
#include <sys/time.h>
#include <time.h>
static long lost(void) { static long hours; return 3600 * hours++; }
int clock_gettime(clockid_t c, struct timespec *t) { REAL(clock_gettime); int r = real(c, t); if (c == CLOCK_REALTIME) t->tv_sec -= lost(); return r; }
int gettimeofday(struct timeval *t, void *z) { REAL(gettimeofday); int r = real(t, z); t->tv_sec -= lost(); return r; }
time_t time(time_t *t) { REAL(time); time_t now = real(0) - lost(); if (t) *t = now; return now; }
""")
    with Lab("delay=1,100", env=env) as lab:
        began = time.monotonic()
        lab.send("1", "2")
        assert lab.arrives(2) == "2 1"
        assert time.monotonic() - began > 0.095, "the delayed datagram came too early"


@pytest.mark.parametrize("instruction", ["fly=1", "drop", "drop=x", "hold=3", "reply-delay=1"])
def test_an_instruction_that_cannot_be_read(instruction):
    r = run(free_port(socket.SOCK_DGRAM), 9, "copy=1", instruction)
    assert r.returncode == 1
    assert r.stderr != b""
