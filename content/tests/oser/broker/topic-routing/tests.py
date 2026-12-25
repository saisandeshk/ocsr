import os
import pathlib
import re
import shutil
import signal
import socket
import tempfile
import time

import pytest

from serving import Line, Program, fail, run, until


class Client(Line):
    """A client of ours. It has said nothing yet."""

    def __init__(self, path):
        super().__init__(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        try:
            self.s.connect(str(path))
        except OSError as e:
            fail(f"No connection to your broker ({e.strerror}).")

    def says(self, text):
        self.send(text.encode())

    def gets(self):
        """The next message."""
        return self.some().decode()

    def follow(self, *topics):
        for topic in topics:
            self.says(f"subscribe {topic}")
            assert self.gets() == f"subscribed {topic}"
        return self


class Broker(Program):
    """Your broker, waiting at its path."""

    def __init__(self, folder):
        self.path = folder / "socket"
        self.name = f"/ocsr-test-{os.getpid()}"
        self.clients = []
        super().__init__("serve", self.path, self.name)

        def ready():
            if self.p.poll() is not None:
                fail(f"Your broker ended with status {self.p.returncode} instead of waiting.")
            rows = pathlib.Path("/proc/net/unix").read_text().splitlines()
            return any(r.endswith(f" {self.path}") and r.split()[3] == "00010000" for r in rows)  # it accepts connections

        until(ready, "Nothing listens at the path.")

    def __exit__(self, *_):
        for c in self.clients:
            c.s.close()
        super().__exit__()

    def client(self):
        self.clients.append(Client(self.path))
        return self.clients[-1]

    def counts(self):
        """What `status` prints, as three numbers."""
        r = run("status", self.name)
        m = re.fullmatch(r"published (\d+), delivered (\d+), dropped (\d+)\n", r.stdout.decode())
        if r.returncode or not m:
            fail(f"status printed {r.stdout.decode()!r} and ended with {r.returncode}.")
        return tuple(map(int, m.groups()))

    def counts_when(self, ready):
        """The counters as soon as they are ready: a message can arrive a moment before it is counted."""
        end = time.monotonic() + 3
        while not ready(now := self.counts()) and time.monotonic() < end:
            time.sleep(0.005)
        return now

    def has_counted(self, *wanted):
        now = self.counts_when(lambda now: now == wanted)
        assert now == wanted, "published, delivered and dropped"


@pytest.fixture
def folder():
    folder = pathlib.Path(tempfile.mkdtemp(prefix="tr-"))
    yield folder
    shutil.rmtree(folder)
    pathlib.Path(f"/dev/shm/ocsr-test-{os.getpid()}").unlink(missing_ok=True)


@pytest.fixture
def broker(folder):
    with Broker(folder) as b:
        yield b


def test_one_publication_two_deliveries(broker):
    first, second = broker.client().follow("build"), broker.client().follow("build")
    other = broker.client().follow("music")
    broker.client().says("publish build done")
    assert first.gets() == "build done"
    assert second.gets() == "build done"
    assert other.is_silent()
    broker.has_counted(1, 2, 0)


def test_the_text_may_have_blanks(broker):
    c = broker.client().follow("build")
    broker.client().says("publish build all  is done ")
    assert c.gets() == "build all  is done "


def test_a_topic_is_the_whole_word(broker):
    exact = broker.client().follow("build")
    others = [broker.client().follow(t) for t in ("buil", "builds", "Build", "b", "build.done")]
    p = broker.client()
    p.says("publish build 1")
    p.says("publish builder 2")
    p.says("publish build 3")
    assert exact.gets() == "build 1"
    assert exact.gets() == "build 3"
    assert all(o.is_silent(0.02) for o in others)
    broker.has_counted(3, 2, 0)


def test_one_client_can_follow_several_topics(broker):
    c = broker.client().follow("build", "music", "news")
    p = broker.client()
    for message in ("news a", "build b", "music c", "other d", "news e"):
        p.says("publish " + message)
    assert [c.gets() for _ in range(4)] == ["news a", "build b", "music c", "news e"]


def test_who_follows_a_topic_twice_gets_everything_once(broker):
    c = broker.client().follow("build", "build")
    broker.client().says("publish build done")
    assert c.gets() == "build done"
    assert c.is_silent()
    broker.has_counted(1, 1, 0)


def test_a_publication_without_subscribers(broker):
    broker.client().says("publish build done")
    broker.has_counted(1, 0, 0)
    late = broker.client().follow("build")
    assert late.is_silent(), "this subscriber came after the message"


def test_a_publisher_can_follow_its_own_topic(broker):
    c = broker.client().follow("build")
    c.says("publish build mine")
    assert c.gets() == "build mine"


def test_many_topics_and_many_subscribers(broker):
    followers = [broker.client().follow(f"topic{i}") for i in range(100)]
    everyone = [c.follow("all") for c in followers]
    p = broker.client()
    for i in range(100):
        p.says(f"publish topic{i} for {i}")
    p.says("publish all together")
    for i, c in enumerate(everyone):
        assert c.gets() == f"topic{i} for {i}"
        assert c.gets() == "all together"
    broker.has_counted(101, 200, 0)


def test_what_is_no_command_is_ignored(broker):
    c, p = broker.client().follow("build"), broker.client()
    for nonsense in ("hello", "subscribe", "unknown build done", "publish build " + "x" * 1011):
        p.says(nonsense)
    p.says("publish build done")
    assert c.gets() == "build done"
    broker.has_counted(1, 1, 0)


def test_the_longest_message(broker):
    c = broker.client().follow("t" * 64)
    text = "x" * (1024 - len("publish  ") - 64)
    broker.client().says(f"publish {'t' * 64} {text}")
    assert c.gets() == f"{'t' * 64} {text}"


def test_who_is_gone_gets_nothing_and_counts_nothing(broker):
    stays, leaves = broker.client().follow("build"), broker.client().follow("build")
    leaves.s.close()
    p = broker.client()
    p.says("publish build 1")
    assert stays.gets() == "build 1"
    broker.has_counted(1, 1, 0)


def test_a_new_client_does_not_inherit_the_topics_of_an_old_one(broker):
    p = broker.client().follow("sign")
    for _ in range(5):
        old = broker.client().follow("build")
        old.s.close()
        new = broker.client().follow("music")  # it may well get the same number
        p.says("publish build done")
        p.says("publish sign now")
        assert p.gets() == "sign now"
        assert new.is_silent(0.02), "a message came that this client never asked for"
        new.s.close()


@pytest.mark.parametrize("subscriber_first", [True, False], ids=["one", "the other"])
def test_a_subscriber_can_vanish_at_any_moment(broker, subscriber_first):
    """The broker learns at the same time that a subscriber is gone and that there is something for it."""
    clients = [broker.client(), broker.client()]
    leaves, p = clients if subscriber_first else clients[::-1]
    leaves.follow("build")
    p.follow("sign")
    os.kill(broker.pid, signal.SIGSTOP)
    leaves.s.close()
    for i in range(10):
        p.says(f"publish build {i}")
    p.says("publish sign still here")
    os.kill(broker.pid, signal.SIGCONT)
    assert p.gets() == "sign still here"
    assert broker.is_running()


MANY = 3000  # messages of 1000 bytes: far more than the queue and the sockets hold together


def flood(broker, reader):
    """Publishes many messages for a subscriber that reads each at once and one that reads none. Returns the counters."""
    p = broker.client()
    for i in range(MANY):
        message = f"build {i} ".ljust(1000, "x")
        p.says("publish " + message)
        assert reader.gets() == message
    now = broker.counts_when(lambda now: now[1] + now[2] == 2 * MANY - 64)
    assert now[0] == MANY
    assert now[1] + now[2] == 2 * MANY - 64, "delivered and dropped. The other 64 wait in the queue"
    return now


def test_a_subscriber_that_does_not_read_holds_up_nobody(broker):
    _, quick = broker.client().follow("build"), broker.client().follow("build")
    _, delivered, dropped = flood(broker, quick)
    assert dropped > MANY / 2, f"dropped, {delivered} delivered: a queue has 64 places"
    assert broker.memory() < 20, "megabytes are in use"


def test_a_slow_subscriber_gets_what_was_not_dropped(broker):
    slow, quick = broker.client().follow("build"), broker.client().follow("build")
    _, _, dropped = flood(broker, quick)
    for i in range(MANY - dropped):
        assert slow.gets().split()[1] == str(i)
    assert slow.is_silent()
    broker.has_counted(MANY, 2 * MANY - dropped, dropped)
    broker.client().says("publish build again")
    assert slow.gets() == "build again"


def test_what_waited_for_a_client_is_gone_with_it(broker):
    slow, quick = broker.client().follow("build"), broker.client().follow("build")
    _, delivered, dropped = flood(broker, quick)
    slow.s.close()
    again = broker.client().follow("build")
    broker.client().says("publish build new")
    assert quick.gets() == "build new"
    assert again.gets() == "build new", "after subscribing again"
    assert again.is_silent()
    broker.has_counted(MANY + 1, delivered + 2, dropped)


def test_it_sleeps_while_nothing_happens(broker):
    c = broker.client().follow("build")
    broker.client().says("publish build one")
    assert c.gets() == "build one"
    assert broker.busy(0.2) < 0.4, "of the time the broker kept the processor busy"


def test_it_sleeps_while_a_subscriber_does_not_read(broker):
    _, quick = broker.client().follow("build"), broker.client().follow("build")
    flood(broker, quick)
    assert broker.busy(0.2) < 0.4, "of the time the broker kept the processor busy"


@pytest.mark.parametrize("waiting", [False, True], ids=["nothing waits", "a subscriber does not read"])
def test_sigterm_ends_it_and_removes_its_names(broker, waiting):
    clients = [broker.client().follow("build") for _ in range(2)]
    if waiting:
        flood(broker, clients[0])
    broker.p.send_signal(signal.SIGTERM)
    assert broker.status() == 0
    assert not broker.path.exists(), "the path is still there"
    assert not pathlib.Path("/dev/shm" + broker.name).exists(), "the counters are still there"


def test_without_a_broker_there_is_no_status(folder):
    r = run("status", f"/ocsr-test-{os.getpid()}")
    assert (r.returncode, r.stdout) == (1, b"")
    assert r.stderr != b""


def test_a_second_broker_does_not_disturb_the_first(broker):
    c = broker.client().follow("build")
    broker.client().says("publish build 1")
    assert c.gets() == "build 1"
    r = run("serve", broker.path, broker.name)
    assert r.returncode == 1
    assert r.stderr != b""
    broker.has_counted(1, 1, 0)
    broker.client().says("publish build 2")
    assert c.gets() == "build 2"
    broker.has_counted(2, 2, 0)


def test_after_a_crash_the_counters_begin_at_zero(folder):
    with Broker(folder) as b:
        b.client().says("publish build done")
        b.has_counted(1, 0, 0)
    b.path.unlink()  # this one was killed
    with Broker(folder) as b:
        b.has_counted(0, 0, 0)
