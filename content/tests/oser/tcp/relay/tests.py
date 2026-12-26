import socket
import threading
import time
from contextlib import contextmanager

from serving import Listener, Program, connect, free_port, same, stingy, until

ALPHABET = b"abcdefghijklmnopqrstuvwxyz"


@contextmanager
def relay(milliseconds=5000, room=None, env=None):
    """Your relay between senders, who connect to its port, and a reader of ours."""
    with Listener(room=room) as listener:
        port = free_port()
        with Program(port, listener.port, milliseconds, env=env) as p:
            with listener.accept() as reader:
                p.opens(port)
                yield p, port, reader


def push(line):
    """Sends until nothing more is taken for a while, but no more than 100 MB. Returns how much went through."""
    line.s.settimeout(0.15)
    data, sent = b"x" * 65536, 0
    while sent < 100_000_000:
        try:
            sent += line.s.send(data)
        except OSError:
            break
    return sent


def test_what_a_sender_sends_the_reader_gets():
    with relay() as (_, port, reader), connect(port) as sender:
        sender.send(b"red")
        assert reader.receive(3) == b"red"
        sender.send(b"blue")
        assert reader.receive(4) == b"blue"


def test_what_was_sent_before_the_end_still_arrives():
    with relay() as (_, port, reader):
        with connect(port) as sender:
            sender.send(ALPHABET * 1000)
        assert reader.receive(26000) == ALPHABET * 1000


def test_senders_come_and_go():
    with relay() as (p, port, reader):
        for word in (b"first", b"second", b"third"):
            with connect(port) as sender:
                sender.send(word)
            assert reader.receive(len(word)) == word
        connect(port).reset()
        with connect(port) as sender:
            sender.send(b"still there")
            assert reader.receive(11) == b"still there"
        assert p.is_running()


def test_several_senders_at_the_same_time():
    with relay() as (_, port, reader):
        lines = [connect(port) for _ in ALPHABET]
        for _ in range(50):
            for i, line in enumerate(lines):
                line.send(ALPHABET[i : i + 1] * 20)
        got = reader.receive(26 * 50 * 20)
        for line in lines:
            line.s.close()
        same(bytes(sorted(got)), bytes(sorted(ALPHABET * 50 * 20)))


def test_the_bytes_of_one_sender_keep_their_order():
    data = b"".join(b"%06d " % i for i in range(300000))
    with relay() as (_, port, reader), connect(port) as sender:
        t = threading.Thread(target=sender.s.sendall, args=(data,), daemon=True)
        t.start()
        same(reader.receive(len(data)), data)


def test_a_reader_that_pauses_holds_the_senders_back():
    with relay(room=4096) as (p, port, reader), connect(port) as one, connect(port) as two:
        push(one)
        push(two)
        assert p.is_running()
        assert p.memory() < 20, "megabytes are in use, so the relay goes on reading"
        assert push(one) + push(two) < 1 << 20, "the relay still takes bytes that nobody reads"


def test_while_it_is_paused_it_does_not_use_the_processor():
    with relay(room=4096) as (p, port, reader), connect(port) as sender:
        gone = connect(port)
        push(sender)
        gone.reset()  # poll tells this even to those who did not ask
        assert p.busy(0.3) < 0.3


def test_after_the_pause_nothing_is_missing():
    with relay(room=4096) as (p, port, reader), connect(port) as sender:
        sent = push(sender)
        sender.s.close()
        reader.s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
        same(reader.receive(sent), b"x" * sent)


def test_while_nothing_happens_it_does_not_use_the_processor():
    with relay() as (p, port, reader), connect(port) as sender:
        sender.send(b"a")
        assert reader.receive(1) == b"a"
        assert p.busy(0.3) < 0.3


def test_when_only_a_few_bytes_go_at_a_time():
    """The relay reads faster than it writes, so bytes still wait when the sender ends."""
    with relay(env=stingy()) as (_, port, reader):
        with connect(port) as sender:
            sender.send_all_and_finish(ALPHABET * 100)
        same(reader.receive(2600), ALPHABET * 100)


def test_a_sender_that_says_nothing_is_disconnected():
    with relay(milliseconds=200) as (p, port, reader), connect(port) as quiet, connect(port) as busy:
        began = time.monotonic()
        while time.monotonic() - began < 0.6:
            busy.send(b"x")
            time.sleep(0.02)
        assert quiet.rest() == b""
        busy.send(b"!")
        until(lambda: b"!" in reader.some(), "What the busy sender sent did not arrive.")
        assert p.is_running()


def test_a_reader_that_takes_nothing_ends_the_relay():
    with relay(milliseconds=200, room=4096) as (p, port, reader), connect(port) as sender:
        push(sender)
        assert p.status() == 1


def test_a_reader_that_closes_ends_the_relay():
    with relay() as (p, port, reader), connect(port) as sender:
        sender.send(b"a")
        assert reader.receive(1) == b"a"
        reader.s.close()
        assert p.status() == 1


def test_a_quiet_reader_is_no_reason_to_end():
    with relay(milliseconds=150) as (p, port, reader):
        time.sleep(0.5)
        assert p.is_running(), "nothing waited for the reader"
        with connect(port) as sender:
            sender.send(b"hello")
            assert reader.receive(5) == b"hello"
