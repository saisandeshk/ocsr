import subprocess
import time
from contextlib import contextmanager

from serving import Mailbox, Program, Relay, fail, free_port, run, socket


def message(session, number, text, kind=b"D"):
    return kind + session.to_bytes(4, "big") + number.to_bytes(4, "big") + text


def acknowledgement(datagram):
    return b"A" + datagram[1:9]


@contextmanager
def receiver():
    port = free_port(socket.SOCK_DGRAM)
    with Program("receiver", port, stdout=subprocess.PIPE).opens(port, "udp") as p:
        yield p, port


@contextmanager
def sender(box, *words):
    with Program("sender", "127.0.0.1", box.port, *words, stderr=subprocess.PIPE) as p:
        yield p


def after(box, old):
    """The first datagram that is another one than this. A machine that is slow for a moment lets the old one be repeated."""
    while (got := box.receive("The next message did not come."))[0] == old:
        pass
    return got[0]


def printed(p):
    """What the receiver has printed until now. It prints before it acknowledges, so nothing is on the way."""
    p.p.kill()
    return p.p.stdout.read()


def test_the_receiver_prints_and_acknowledges():
    with receiver() as (p, port), Mailbox() as box:
        box.send(message(7, 1, b"one"), port)
        assert p.p.stdout.readline() == b"one\n"
        assert box.receive("No acknowledgement came.") == (b"A\0\0\0\7\0\0\0\1", port)


def test_the_sender_numbers_its_messages():
    with Mailbox() as box, sender(box, "one", "two") as p:
        first, port = box.receive()
        assert (first[:1], first[5:]) == (b"D", b"\0\0\0\1one")
        box.send(acknowledgement(first), port)
        second = after(box, first)
        assert second == b"D" + first[1:5] + b"\0\0\0\2two"
        box.send(acknowledgement(second), port)
        assert p.status() == 0


def test_both_together():
    with receiver() as (p, port):
        words = [f"word {i}" for i in range(1, 101)] + ["", "the end"]
        r = run("sender", "127.0.0.1", port, *words)
        assert r.returncode == 0, r.stderr
        assert printed(p).decode().split("\n")[:-1] == words


def test_one_message_at_a_time():
    with Mailbox() as box, sender(box, "one", "two"):
        first, _ = box.receive()
        for _ in range(2):
            assert box.receive()[0] == first, "another message was sent before the first was acknowledged"


def test_a_lost_message_is_sent_again():
    with receiver() as (p, port), Relay(port, there=lambda data, n: [] if n == 2 else [data]) as relay:
        assert run("sender", "127.0.0.1", relay.port, "one", "two", "three").returncode == 0
        assert printed(p) == b"one\ntwo\nthree\n"


def test_only_the_reply_to_message_7_is_lost():
    seen = []

    def there(data, n):
        seen.append(int.from_bytes(data[5:9], "big"))
        return [data]

    with receiver() as (p, port), Relay(port, there, back=lambda data, n: [] if n == 7 else [data]) as relay:
        r = run("sender", "127.0.0.1", relay.port, *"abcdefghi", within=2)
        assert printed(p) == b"a\nb\nc\nd\ne\nf\ng\nh\ni\n"
        assert r.returncode == 0, r.stderr
        assert seen.count(7) >= 2


def test_a_repeated_message_is_acknowledged_again_but_printed_once():
    with receiver() as (p, port), Mailbox() as box:
        for number, text in [(1, b"one"), (1, b"one"), (2, b"two"), (1, b"one"), (2, b"two"), (3, b"three")]:
            box.send(message(7, number, text), port)
            assert box.receive(f"Message {number} was not acknowledged.")[0] == message(7, number, b"", b"A")
        assert printed(p) == b"one\ntwo\nthree\n"


def test_a_new_session_begins_with_1_again():
    with receiver() as (p, port):
        for words in (["one", "two"], ["one", "two"], ["three"]):
            assert run("sender", "127.0.0.1", port, *words).returncode == 0
        assert printed(p) == b"one\ntwo\none\ntwo\nthree\n"


def test_a_message_that_is_not_the_next_is_ignored():
    with receiver() as (p, port), Mailbox() as box:
        box.send(message(7, 1, b"one"), port)
        box.receive()
        for ahead in (message(7, 3, b"three"), message(8, 2, b"of another session")):
            box.send(ahead, port)
            assert box.is_empty(), "it was acknowledged"
        assert printed(p) == b"one\n"


def test_what_is_no_message_is_ignored():
    with receiver() as (p, port), Mailbox() as box:
        for junk in (b"", b"D", b"D\0\0\0\7\0\0\0", message(7, 1, b"one", b"A"), message(7, 0, b"zero"), b"hello, receiver"):
            box.send(junk, port)
        assert box.is_empty(), "it was acknowledged"
        box.send(message(7, 1, b"one"), port)
        box.receive()
        assert printed(p) == b"one\n"


def test_only_the_right_acknowledgement_counts():
    with Mailbox() as box, Mailbox() as stranger, sender(box, "one", "two") as p:
        first, port = box.receive()
        session = int.from_bytes(first[1:5], "big")
        box.send(acknowledgement(first), port)
        second = after(box, first)
        assert second[9:] == b"two"
        box.send(acknowledgement(first), port)  # once more, as after a retry
        box.send(message(session ^ 1, 2, b"", b"A"), port)
        box.send(message(session, 2, b"", b"D"), port)
        box.send(b"A", port)
        stranger.send(acknowledgement(second), port)
        assert box.receive()[0] == second, "the message has to be sent again"
        assert p.is_running()
        box.send(acknowledgement(second), port)
        assert p.status() == 0


def test_it_waits_longer_each_time_and_then_gives_up():
    with Mailbox() as box, sender(box, "one", "two") as p:
        times = []
        for _ in range(4):
            data, _ = box.receive("The message was sent only a few times.")
            assert data[9:] == b"one"
            times.append(time.monotonic())
        for i, wait in enumerate((0.1, 0.2, 0.4)):
            gap = times[i + 1] - times[i]
            if gap < 0.8 * wait or gap > 1.8 * wait + 0.1:
                fail(f"Between attempt {i + 1} and {i + 2} were {gap * 1000:.0f} ms, not {wait * 1000:.0f}.")
        assert p.status(within=2) == 1
        assert p.p.stderr.read() != b""
        assert box.is_empty(0.01), "there was a fifth attempt"


def test_other_datagrams_do_not_put_off_the_next_attempt():
    with Mailbox() as box, sender(box, "one"):
        _, port = box.receive()
        began = time.monotonic()
        while box.is_empty(0.02):
            box.send(b"noise", port)
            if time.monotonic() - began > 0.6:
                fail("The message was not sent again while other datagrams kept coming.")


def test_every_message_begins_with_a_short_wait():
    with Mailbox() as box, sender(box, "one", "two"):
        for _ in range(3):
            data, port = box.receive()
        box.send(acknowledgement(data), port)
        assert after(box, data)[9:] == b"two"
        began = time.monotonic()
        box.receive()
        assert time.monotonic() - began < 0.35, "seconds between the first two attempts"


def test_the_receiver_may_start_a_little_later():
    port = free_port(socket.SOCK_DGRAM)
    with Program("sender", "127.0.0.1", port, "one") as s:
        time.sleep(0.15)
        with Program("receiver", port, stdout=subprocess.PIPE) as p:
            assert s.status(within=2) == 0
            assert p.p.stdout.readline() == b"one\n"
