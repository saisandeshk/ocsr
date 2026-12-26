import os
import pathlib
import signal
import socket
import tempfile
import threading

import pytest
import serving
from serving import Line, Printer, fail, run

NAME = f"/ocsr-broker-{os.getpid()}"
MEMORY = pathlib.Path("/dev/shm" + NAME)


@pytest.fixture
def path():
    with tempfile.TemporaryDirectory(prefix="ocsr-", dir="/tmp") as folder:  # a short path has room in an address
        yield pathlib.Path(folder, "broker")
    MEMORY.unlink(missing_ok=True)


@pytest.fixture
def broker(path):
    with Printer("serve", path, NAME) as p:
        p.says("serving")
        yield p


class Client(Line):
    """A connection to your broker. It ends with the test."""

    def __init__(self, path):
        super().__init__(socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET))
        self.s.settimeout(serving.patience)
        try:
            self.s.connect(str(path))
        except OSError as e:
            fail(f"No connection to your broker ({e.strerror or e}).")

    def asks(self, request, answer):
        self.send(request.encode())
        self.gets(answer, f"After {serving.brief(request)}")

    def gets(self, want, when="Now"):
        should = f"{when}, {serving.brief(want)} should come"
        got = self.some(why=f"{should}, but nothing comes.").decode(errors="replace")
        if got != want:
            fail(f"{should}, but {serving.brief(got) if got else 'the end of the connection'} comes.")

    def follows(self, *topics):
        for topic in topics:
            self.asks(f"subscribe {topic}", f"subscribed {topic}")
        return self

    def publishes(self, *messages):
        for message in messages:
            self.send(f"publish {message}".encode())

    def gets_nothing(self, why):
        if not self.is_silent(0.03):
            fail(f"{why}, but this comes: {serving.brief(self.some().decode(errors='replace'))}")


@pytest.fixture
def client(path, broker):
    ours = []

    def make():
        ours.append(Client(path))
        return ours[-1]

    yield make
    for one in ours:
        one.s.close()


def status():
    r = run("status", NAME)
    lines = [line.split(" ") for line in r.stdout.decode(errors="replace").splitlines()]
    if r.returncode != 0 or [line[0] for line in lines] != ["published", "delivered", "pending", "dropped"] or not all(line[1:] and line[1].isdigit() for line in lines):
        fail(f"status ended with status {r.returncode} and printed {r.stdout!r}.")
    return tuple(int(line[1]) for line in lines)


def counts(published, delivered, pending, dropped):
    """Waits until the totals are these."""
    want, got = (published, delivered, pending, dropped), []

    def right():
        got[:] = status()
        return tuple(got) == want

    end = serving.time.monotonic() + serving.patience
    while not right():
        if serving.time.monotonic() > end:
            names = "published {}, delivered {}, pending {}, dropped {}"
            serving.give_up(f"The status should be {names.format(*want)}, but it is {names.format(*got)}.")


def test_two_of_three_clients_follow_the_topic(client):
    first, second = client().follows("build"), client().follows("build")
    third = client().follows("music")
    client().publishes("build done")
    first.gets("build done")
    second.gets("build done")
    third.gets_nothing("Only build was published, not music")
    counts(1, 2, 0, 0)


def test_the_totals_begin_at_zero(client):
    assert status() == (0, 0, 0, 0)


def test_the_text_is_everything_behind_the_topic(client):
    one = client().follows("build")
    for text in ("done", " two  spaces ", "publish build done", "x" * 1000):
        one.publishes(f"build {text}")
        one.gets(f"build {text}")


def test_messages_arrive_in_their_order(client):
    one = client().follows("a", "b")
    messages = [f"{'ab'[i % 3 == 0]} {i}" for i in range(50)]
    client().publishes(*messages)
    for message in messages:
        one.gets(message)


def test_a_message_that_nobody_follows(client):
    one = client()
    one.publishes("build done")
    counts(1, 0, 0, 0)
    one.follows("build")
    one.gets_nothing("The message was published before the subscription")


def test_only_the_same_topic_matches(client):
    one = client().follows("build")
    client().publishes("builds 1", "buil 2", "Build 3", "build/linux 4", "b 5", "build 6")
    one.gets("build 6")
    counts(6, 1, 0, 0)


def test_many_topics_stay_apart(client):
    topics = [f"topic-{i}" for i in range(1000)]
    everything, one = client().follows(*topics), client().follows("topic-500")
    for topic in topics:
        everything.publishes(f"{topic} is on")
        everything.gets(f"{topic} is on")
    one.gets("topic-500 is on")
    one.gets_nothing("It follows a single topic")
    counts(1000, 1001, 0, 0)


def test_a_second_subscription_changes_nothing(client):
    one = client().follows("build", "build", "build")
    one.publishes("build done")
    one.gets("build done")
    one.gets_nothing("Each message comes once")
    counts(1, 1, 0, 0)


@pytest.mark.parametrize(
    "request_",
    ["hello", "subscribe", "subscribe ", "subscribe two topics", "subscribe " + "t" * 32, "publish build", "publish build ", "publish  done", "publish " + "t" * 32 + " done", "publish build " + "x" * 1001, "x" * 5000],
    ids=["another_word", "no_topic", "empty_topic", "two_topics", "long_topic", "no_text", "empty_text", "publish_empty_topic", "publish_long_topic", "long_text", "long_packet"],
)
def test_a_bad_request_is_answered_and_the_connection_goes_on(client, request_):
    one = client()
    one.asks(request_, "error")
    one.follows("t" * 31)
    one.publishes("t" * 31 + " done")
    one.gets("t" * 31 + " done")
    counts(1, 1, 0, 0)


def test_the_requests_before_a_hangup_count(broker, client):
    one, publisher = client().follows("build"), client()
    broker.signal(signal.SIGSTOP)
    publisher.publishes(*(f"build {i}" for i in range(50)))
    publisher.s.close()
    broker.signal(signal.SIGCONT)
    for i in range(50):
        one.gets(f"build {i}")
    counts(50, 50, 0, 0)


def test_a_client_that_has_gone_gets_no_copies(client):
    one, other = client().follows("build"), client().follows("build")
    one.publishes("build 1")
    one.gets("build 1")
    counts(1, 2, 0, 0)
    other.s.close()
    after_the_hangup(client)
    one.publishes("build 2")
    one.gets("build 2")
    counts(2, 3, 0, 0)


def after_the_hangup(client):
    """What was closed before is known to the broker when it answers a client that has come later, and once more."""
    late = client()
    late.asks("hello", "error")
    late.asks("hello", "error")


def test_a_new_client_does_not_inherit_the_topics_of_an_old_one(client):
    for i in range(3):
        client().follows("build", "music").s.close()
    after_the_hangup(client)
    fresh = [client() for _ in range(5)]
    for one in fresh:
        one.asks("hello", "error")
    fresh[0].publishes("build done", "music on")
    counts(2, 0, 0, 0)
    for one in fresh:
        one.gets_nothing("This client has no subscription")


def test_a_message_for_a_client_that_goes_away_at_the_same_moment(broker, client):
    for _ in range(5):
        going, publisher = client().follows("build"), client()
        broker.signal(signal.SIGSTOP)
        publisher.publishes("build done", "build again")
        going.s.close()
        broker.signal(signal.SIGCONT)
        publisher.asks("hello", "error")
    if not broker.is_running():
        fail("The broker is gone.")


LONG = "x" * 900


def stall(client):
    """A client that follows build and does not read, and so many messages that some are dropped for it. Another one reads
    everything. Returns the first, the second and the number of messages."""
    slow, quick, n = client().follows("build"), client().follows("build"), 0
    while n < 10000 and (n % 200 or status()[3] == 0):
        quick.publishes(f"build {n} {LONG}")
        quick.gets(f"build {n} {LONG}", "While another client does not read")
        n += 1
    return slow, quick, n


def settled(copies):
    """The totals once all copies are accounted for."""
    serving.until(lambda: sum(status()[1:]) == copies, f"There were {copies} copies, but delivered, pending and dropped do not come to that number.")
    return status()


def test_a_client_that_does_not_read_holds_nobody_up(client):
    _, _, n = stall(client)
    published, delivered, pending, dropped = settled(2 * n)
    if published != n or pending != 16 or dropped == 0:
        fail(f"One of two clients read none of {n} messages. 16 should be pending and some dropped, but pending is {pending}, dropped {dropped} and published {published}.")


def test_a_slow_client_gets_what_was_delivered_and_what_waits(client):
    slow, quick, n = stall(client)
    _, delivered, pending, dropped = settled(2 * n)
    for i in range(delivered - n + pending):
        slow.gets(f"build {i} {LONG}", "When the slow client reads again")
    slow.gets_nothing("The rest was dropped")
    counts(n, 2 * n - dropped, 0, dropped)
    quick.publishes("build again")
    slow.gets("build again")
    quick.gets("build again")


def test_the_waiting_messages_of_a_client_that_goes_away_are_dropped(client):
    slow, quick, n = stall(client)
    _, delivered, pending, dropped = settled(2 * n)
    slow.s.close()
    counts(n, delivered, 0, dropped + pending)
    fresh = client().follows("build")
    fresh.gets_nothing("This client is new, and nothing was published since then")
    quick.publishes("build again")
    fresh.gets("build again")
    counts(n + 1, delivered + 2, 0, dropped + pending)


def test_the_totals_belong_to_one_moment(client):
    # The more copies a message has, the longer the moment in which some of them are not counted yet.
    readers = [client().follows("build") for _ in range(40)]
    publisher, over = client(), threading.Event()

    def publish():
        while not over.is_set():
            publisher.s.send(b"publish build done")
            for one in readers:
                one.s.recv(100)

    thread = threading.Thread(target=publish, daemon=True)
    thread.start()
    try:
        for _ in range(150):
            published, delivered, pending, dropped = status()
            if delivered + pending + dropped != 40 * published:
                fail(f"40 clients follow the topic, so {published} messages make {40 * published} copies. But delivered {delivered}, pending {pending} and dropped {dropped} make {delivered + pending + dropped}.")
    finally:
        over.set()
        thread.join(serving.patience)


def test_fifty_clients(client):
    clients = [client().follows("build") for _ in range(50)]
    clients[7].publishes("build done")
    for one in clients:
        one.gets("build done")
    counts(1, 50, 0, 0)


def test_a_broker_with_nothing_to_do_uses_no_processor(broker, client):
    one = client().follows("build")
    one.publishes("build done")
    one.gets("build done")
    if broker.busy(0.2) > 0.3:
        fail("Nothing happens, but your broker keeps a processor busy.")


def test_a_client_that_does_not_read_keeps_no_processor_busy(broker, client):
    stall(client)
    if broker.busy(0.2) > 0.3:
        fail("A client does not read, and your broker keeps a processor busy while it waits for it.")


def test_sigterm_removes_the_path_and_the_totals(path, broker, client):
    client().follows("build")
    if not path.is_socket() or not MEMORY.exists():
        fail("The broker serves, but its socket or its shared memory object is not there.")
    broker.signal(signal.SIGTERM)
    broker.ends(0)
    if path.exists() or MEMORY.exists():
        fail(f"The broker has ended, but its {'path' if path.exists() else 'shared memory object'} is still there.")
    assert run("status", NAME).returncode == 1


def test_sigterm_does_not_wait_for_a_client_that_does_not_read(broker, client):
    stall(client)
    broker.signal(signal.SIGTERM)
    broker.ends(0)


def test_what_is_at_the_path_stays_there(path):
    path.write_text("mine")
    r = run("serve", path, NAME, why="There is a file at the path, but the broker goes on.")
    assert (r.returncode, path.read_text()) == (1, "mine")
    if MEMORY.exists():
        fail("The broker could not begin, but its shared memory object is there.")


def test_a_second_broker_leaves_the_first_one_alone(path, broker, client):
    one, second = client().follows("build"), path.with_name("second")
    r = run("serve", second, NAME, why="The name belongs to another broker, but this one goes on.")
    assert r.returncode == 1
    if second.exists():
        fail("The second broker could not begin, but its path is there.")
    one.publishes("build done")
    one.gets("build done")
    counts(1, 1, 0, 0)


def test_the_status_of_no_broker(path):
    r = run("status", NAME)
    assert (r.returncode, r.stdout) == (1, b"")
