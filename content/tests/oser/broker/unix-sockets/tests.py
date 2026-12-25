import pathlib
import resource
import signal
import socket
import tempfile

import pytest
import serving
from serving import Line, Printer, Program, fail, give_up, run


@pytest.fixture
def path():
    with tempfile.TemporaryDirectory(prefix="ocsr-", dir="/tmp") as folder:  # a short path has room in an address
        yield pathlib.Path(folder, "talk")


def listening(path):
    p = Printer("listen", path)
    try:
        p.says("listening")
    except BaseException:
        p.__exit__()
        raise
    return p


def connect(path):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    s.settimeout(serving.patience)
    try:
        s.connect(str(path))
    except OSError as e:
        s.close()
        fail(f"No connection to your listener ({e.strerror or e}).")
    return Line(s)


class OurListener:
    """A listener of the tests, for your sender."""

    def __init__(self, path):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.s.bind(str(path))
        self.s.listen()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.s.close()

    def accept(self):
        self.s.settimeout(serving.patience)
        try:
            return Line(self.s.accept()[0])
        except TimeoutError:
            give_up("Your sender did not connect.")

    def nobody_came(self):
        self.s.settimeout(0.01)
        try:
            self.s.accept()[0].close()
        except TimeoutError:
            return True


def test_two_messages_and_the_end_of_the_sender(path):
    with listening(path) as p:
        r = run("send", path, "red", "blue")
        if r.returncode != 0:
            fail(f"send ended with status {r.returncode}. On standard error: {r.stderr.decode(errors='replace')!r}")
        p.says("1 opened", "1 red", "1 blue", "1 closed")


def test_the_sender_puts_each_message_in_a_packet_of_its_own(path):
    with OurListener(path) as us, Program("send", path, "red", "light blue", "x" * 1000) as p, us.accept() as line:
        for want in (b"red", b"light blue", b"x" * 1000, b""):
            got = line.some()
            if got != want:
                fail(f"The next packet should be {want[:20]!r} with {len(want)} bytes, but it is {got[:20]!r} with {len(got)} bytes.")
        assert p.status() == 0


def test_messages_that_arrive_together_stay_apart(path):
    with listening(path) as p, connect(path) as line:
        p.says("1 opened")
        p.signal(signal.SIGSTOP)
        for word in ("a", "bc", "def"):
            line.send(word.encode())
        p.signal(signal.SIGCONT)
        p.says("1 a", "1 bc", "1 def")


def test_a_line_is_out_while_the_connection_is_open(path):
    with listening(path) as p, connect(path) as line:
        p.says("1 opened")
        line.send(b"red")
        p.says("1 red")
        p.silent(0.05, "Nothing more was sent, but there is a line")


def test_every_connection_has_a_new_number(path):
    with listening(path) as p:
        for i in range(1, 5):
            with connect(path) as line:
                line.send(b"red")
            p.says(f"{i} opened", f"{i} red", f"{i} closed")


def test_a_silent_connection_holds_nobody_up(path):
    with listening(path) as p, connect(path) as first:
        p.says("1 opened")
        with connect(path) as second:
            p.says("2 opened")
            second.send(b"red")
            p.says("2 red")
            first.send(b"blue")
            p.says("1 blue")
        p.says("2 closed")
        first.send(b"green")
        p.says("1 green")


def test_what_was_sent_before_the_end_is_not_lost(path):
    with listening(path) as p:
        with connect(path) as line:
            p.says("1 opened")
            p.signal(signal.SIGSTOP)
            for i in range(20):
                line.send(b"word %d" % i)
        p.signal(signal.SIGCONT)  # now the messages and the end are there at once
        p.says(*(f"1 word {i}" for i in range(20)), "1 closed")


def test_a_message_of_1000_bytes(path):
    with listening(path) as p, connect(path) as line:
        line.send(b"x" * 1000)
        p.says("1 opened", "1 " + "x" * 1000)


@pytest.mark.parametrize("length", [1001, 5000])
def test_a_longer_packet_is_told_and_the_next_one_is_read(path, length):
    with listening(path) as p, connect(path) as line:
        line.send(b"x" * length)
        line.send(b"red")
        p.says("1 opened", "1 too long", "1 red")


def test_the_sender_sends_nothing_when_a_word_is_too_long_or_empty(path):
    for word in ("x" * 1001, ""):
        with OurListener(path) as us:
            r = run("send", path, "red", word)
            if r.returncode != 1:
                fail(f"A word has {len(word)} bytes, but send ends with status {r.returncode}.")
            if not us.nobody_came():
                with us.accept() as line:
                    fail(f"A word has {len(word)} bytes, but send has sent something: {line.some()[:20]!r}")
        path.unlink()


def test_fifty_connections_at_once(path):
    with listening(path) as p:
        lines = [connect(path) for _ in range(50)]
        try:
            p.says(*(f"{i} opened" for i in range(1, 51)))
            for i in (50, 1, 25):
                lines[i - 1].send(b"red")
                p.says(f"{i} red")
        finally:
            for line in lines:
                line.s.close()


def test_a_closed_connection_leaves_nothing_behind(path):
    with listening(path) as p:
        resource.prlimit(p.pid, resource.RLIMIT_NOFILE, (32, 32))  # so many descriptors can be open
        for i in range(1, 101):
            with connect(path) as line:
                line.send(b"red")
            p.says(f"{i} opened", f"{i} red", f"{i} closed")


def test_a_listener_with_nothing_to_do_uses_no_processor(path):
    with listening(path) as p, connect(path):
        p.says("1 opened")
        with connect(path):
            p.says("2 opened")
        p.says("2 closed")
        if p.busy(0.2) > 0.3:
            fail("Nothing is sent, but your listener keeps a processor busy.")


def test_nobody_listens(path):
    r = run("send", path, "red")
    assert (r.returncode, r.stderr != b"") == (1, True)


def test_the_listener_goes_away_before_everything_is_sent(path):
    with OurListener(path) as us, Program("send", path, *["x" * 1000] * 1000) as p:
        with us.accept() as line:
            line.some()
        p.ends(1)


def test_sigterm_removes_the_path(path):
    with listening(path) as p, connect(path) as line:
        p.says("1 opened")
        if not path.is_socket():
            fail("There is no socket at the path.")
        p.signal(signal.SIGTERM)
        p.ends(0)
        if path.exists():
            fail("The listener has ended, but its path is still there.")
        if line.some() != b"":
            fail("The listener has ended, but something came from it.")


def test_what_is_at_the_path_stays_there(path):
    path.write_text("mine")
    r = run("listen", path, why="There is a file at the path, but listen goes on.")
    assert (r.returncode, path.read_text()) == (1, "mine")


def test_a_second_listener_leaves_the_first_one_alone(path):
    with listening(path) as p:
        r = run("listen", path, why="There is another listener at the path, but listen goes on.")
        assert r.returncode == 1
        with connect(path):
            p.says("1 opened")


def test_a_path_of_107_bytes(path):
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        long = pathlib.Path(folder, "x" * (107 - len(folder) - 1))
        with listening(long) as p:
            assert run("send", long, "red").returncode == 0
            p.says("1 opened", "1 red", "1 closed")


@pytest.mark.parametrize("length", [108, 200])
def test_a_path_that_is_too_long(path, length):
    long = pathlib.Path(path.parent, "x" * (length - len(str(path.parent)) - 1))
    r = run("listen", long, why=f"The path has {length} bytes, but listen goes on.")
    if r.returncode != 1:
        fail(f"The path has {length} bytes, but listen ends with status {r.returncode}.")
    if made := [f.name for f in path.parent.iterdir()]:
        fail(f"The path has {length} bytes, and listen has made a socket with a name of {len(made[0])} letters in place of {len(long.name)}.")
    assert run("send", long, "red").returncode == 1
