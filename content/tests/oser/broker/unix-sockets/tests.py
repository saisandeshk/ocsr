import pathlib
import shutil
import signal
import socket
import subprocess
import tempfile

import pytest

from serving import Line, Output, Program, fail, run, until


@pytest.fixture
def path():
    """A path in a private directory, short enough for an address."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="us-"))
    yield folder / "socket"
    shutil.rmtree(folder)


class Listener(Program):
    """Your listener, waiting at the path."""

    def __init__(self, path):
        super().__init__("listen", path, stdout=subprocess.PIPE)
        self.out = Output(self.p.stdout)

        def ready():
            if self.p.poll() is not None:
                fail(f"Your listener ended with status {self.p.returncode} instead of waiting.")
            rows = pathlib.Path("/proc/net/unix").read_text().splitlines()
            return any(r.endswith(f" {path}") and r.split()[3] == "00010000" for r in rows)  # it accepts connections

        until(ready, "Nothing listens at the path.")


def connect(path):
    """A sender of ours."""
    s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    try:
        s.connect(str(path))
    except OSError as e:
        fail(f"No connection to your listener ({e.strerror}).")
    return Line(s)


def test_red_and_blue_are_two_messages(path):
    with Listener(path) as l, connect(path) as sender:
        sender.send(b"red")
        sender.send(b"blue")
        assert l.out.line() == "1: red"
        assert l.out.line() == "1: blue"
        sender.s.close()
        assert l.out.line() == "1 closed"


def test_every_message_is_printed_when_it_comes(path):
    with Listener(path) as l, connect(path) as sender:
        for word in ("one", "two", "three words here"):
            sender.send(word.encode())
            assert l.out.line() == f"1: {word}"


def test_your_sender_and_your_listener_understand_each_other(path):
    with Listener(path) as l:
        for number in (1, 2):
            assert run("send", path, "red", "blue").returncode == 0
            assert [l.out.line() for _ in range(3)] == [f"{number}: red", f"{number}: blue", f"{number} closed"]


def test_your_sender_adds_nothing_to_a_message(path):
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as s:
        s.bind(str(path))
        s.listen()
        s.settimeout(3)
        with Program("send", path, "red", "x" * 1024) as p:
            line = Line(s.accept()[0])
            assert line.some() == b"red"
            assert line.some() == b"x" * 1024
            assert line.some() == b"", "messages came that nobody asked for"
            assert p.status() == 0


def test_two_senders_at_the_same_time(path):
    with Listener(path) as l, connect(path) as one:
        one.send(b"a")
        assert l.out.line() == "1: a"
        with connect(path) as two:
            two.send(b"b")
            assert l.out.line() == "2: b"
            one.send(b"c")
            assert l.out.line() == "1: c"
        assert l.out.line() == "2 closed"
        one.send(b"d")
        assert l.out.line() == "1: d"


def test_a_silent_sender_holds_up_nobody(path):
    with Listener(path) as l, connect(path), connect(path) as second, connect(path) as third:
        third.send(b"hello")
        assert l.out.line() == "3: hello"
        second.send(b"hi")
        assert l.out.line() == "2: hi"


def test_a_number_is_never_given_twice(path):
    with Listener(path) as l:
        for number in range(1, 6):
            with connect(path) as sender:
                sender.send(b"here")
                assert l.out.line() == f"{number}: here"
            assert l.out.line() == f"{number} closed"


def test_many_senders(path):
    with Listener(path) as l:
        senders = []
        for number in range(1, 101):
            senders.append(connect(path))
            senders[-1].send(b"hello")
            assert l.out.line() == f"{number}: hello"
        for number in (100, 1, 50, 2):
            senders[number - 1].s.close()
            assert l.out.line() == f"{number} closed"
        for number in (3, 49, 51, 99):
            senders[number - 1].send(b"still here")
            assert l.out.line() == f"{number}: still here"
        for sender in senders:
            sender.s.close()


def test_the_longest_message(path):
    with Listener(path) as l, connect(path) as sender:
        sender.send(b"x" * 1024)
        assert l.out.line() == "1: " + "x" * 1024


def test_a_message_that_is_too_long_is_not_printed_in_part(path):
    with Listener(path) as l, connect(path) as sender:
        for size in (1025, 2048, 20000):
            sender.send(b"x" * size)
            sender.send(b"next")
            assert l.out.line() == "1: too long"
            assert l.out.line() == "1: next"


def test_your_sender_refuses_a_message_that_is_too_long(path):
    with Listener(path):
        r = run("send", path, "x" * 1025)
        assert r.returncode == 1
        assert r.stderr != b""


def test_without_a_listener_your_sender_says_so(path):
    r = run("send", path, "red")
    assert r.returncode == 1
    assert r.stderr != b""


def test_sigterm_ends_the_listener_and_its_path(path):
    with Listener(path) as l, connect(path) as sender:
        sender.send(b"red")
        assert l.out.line() == "1: red"
        l.p.send_signal(signal.SIGTERM)
        assert l.status() == 0
        assert not path.exists(), "the path is still there"


def test_what_is_at_the_path_already_is_not_touched(path):
    path.write_text("mine")
    r = run("listen", path)
    assert r.returncode == 1
    assert r.stderr != b""
    assert path.read_text() == "mine"


def test_a_second_listener_does_not_take_the_path_away(path):
    with Listener(path) as l:
        assert run("listen", path).returncode == 1
        with connect(path) as sender:
            sender.send(b"red")
            assert l.out.line() == "1: red"


def test_a_path_that_is_too_long_is_refused(path):
    long = path.with_name("s" * 120)
    for args in ("listen", long), ("send", long, "red"):
        r = run(*args)
        assert r.returncode == 1
        assert r.stderr != b""
    assert list(path.parent.iterdir()) == [], "there is something with a part of the name"


def test_it_sleeps_while_nothing_happens(path):
    with Listener(path) as l, connect(path) as sender:
        sender.send(b"red")
        l.out.line()
        assert l.busy(0.2) < 0.4, "of the time the listener kept the processor busy"
        assert l.is_running()
