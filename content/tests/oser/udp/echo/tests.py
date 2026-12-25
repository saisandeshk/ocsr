import socket
import subprocess
import time
from contextlib import contextmanager

from serving import Mailbox, Program, free_port, run


@contextmanager
def server():
    port = free_port(socket.SOCK_DGRAM)
    with Program("server", port, stdout=subprocess.PIPE).opens(port, "udp") as p:
        yield p, port


@contextmanager
def client(box, *words):
    """Your client, sending these words to a server of ours."""
    with Program("client", "127.0.0.1", box.port, *words, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        yield p


def test_a_datagram_comes_back():
    with server() as (_, port), Mailbox() as box:
        box.send(b"red", port)
        assert box.receive() == (b"red", port)


def test_two_datagrams_stay_two():
    with server() as (_, port), Mailbox() as box:
        box.send(b"red", port)
        box.send(b"blue", port)
        assert box.receive()[0] == b"red"
        assert box.receive()[0] == b"blue"


def test_the_server_says_who_sent_how_much():
    with server() as (p, port), Mailbox() as box:
        box.send(b"red", port)
        assert p.p.stdout.readline() == b"127.0.0.1:%d 3\n" % box.port
        box.send(b"blue", port)
        assert p.p.stdout.readline() == b"127.0.0.1:%d 4\n" % box.port


def test_an_empty_datagram_is_a_datagram():
    with server() as (p, port), Mailbox() as box:
        box.send(b"", port)
        assert box.receive()[0] == b""
        assert p.p.stdout.readline() == b"127.0.0.1:%d 0\n" % box.port
        box.send(b"after it", port)
        assert box.receive()[0] == b"after it"


def test_everyone_gets_their_own():
    with server() as (_, port), Mailbox() as one, Mailbox() as two:
        for i in range(5):
            one.send(b"one %d" % i, port)
            two.send(b"two %d" % i, port)
        for i in range(5):
            assert one.receive()[0] == b"one %d" % i
            assert two.receive()[0] == b"two %d" % i


def test_every_byte_counts_also_zeros():
    with server() as (_, port), Mailbox() as box:
        box.send(bytes(range(256)) * 4, port)
        assert box.receive()[0] == bytes(range(256)) * 4


def test_a_datagram_over_the_limit_is_noticed():
    with server() as (p, port), Mailbox() as box:
        box.send(b"x" * 1025, port)
        assert p.p.stdout.readline() == b"127.0.0.1:%d too long\n" % box.port
        assert box.is_empty(), "a part of the long datagram was returned"
        box.send(b"y" * 1024, port)
        assert box.receive()[0] == b"y" * 1024


def test_the_client_prints_the_replies():
    with server() as (_, port):
        r = run("client", "127.0.0.1", port, "red", "blue", "", "green")
        assert (r.stdout, r.returncode) == (b"red\nblue\n\ngreen\n", 0)


def test_the_client_waits_for_each_reply():
    with Mailbox() as box, client(box, "red", "blue") as p:
        data, port = box.receive()
        assert data == b"red"
        assert box.is_empty(), "the next word was sent before the reply came"
        box.send(b"RED", port)
        data, port = box.receive()
        assert data == b"blue"
        box.send(b"BLUE", port)
        assert p.p.stdout.read() == b"RED\nBLUE\n"
        assert p.status() == 0


def test_a_datagram_from_a_stranger_is_no_reply():
    with Mailbox() as box, Mailbox() as stranger, client(box, "red") as p:
        _, port = box.receive()
        stranger.send(b"wrong", port)
        time.sleep(0.02)
        box.send(b"right", port)
        assert p.p.stdout.read() == b"right\n"


def test_no_reply_comes():
    with Mailbox() as box, client(box, "red", "blue") as p:
        box.receive()
        assert p.status() == 1
        assert p.p.stdout.read() == b""
        assert p.p.stderr.read() != b""


def test_strangers_do_not_keep_the_client_waiting():
    with Mailbox() as box, Mailbox() as stranger, client(box, "red") as p:
        _, port = box.receive()
        began = time.monotonic()
        while p.is_running() and time.monotonic() - began < 2:
            stranger.send(b"wrong", port)
            time.sleep(0.05)
        assert p.status() == 1
        assert time.monotonic() - began < 1.5, "half a second for the reply, whatever else comes"
