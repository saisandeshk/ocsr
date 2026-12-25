import random
import select
import socket
import subprocess
import threading
import time

import pytest
from serving import Listener, Program, SlowDisk, connect, fail, free_port, until


class Client:
    """A client of either copy."""

    def __init__(self, port):
        self.line, self.rest = connect(port), b""

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.line.s.close()

    def send(self, *requests):
        self.line.send(b"".join(r.encode() + b"\n" for r in requests))

    def answer(self):
        while b"\n" not in self.rest:
            piece = self.line.some()
            if not piece:
                fail("Your program closed the connection instead of answering.")
            self.rest += piece
        line, _, self.rest = self.rest.partition(b"\n")
        return line.decode()

    def ask(self, *requests):
        """The answer to the last of these requests."""
        for r in requests:
            self.send(r)
            said = self.answer()
        return said


class Copy(Program):
    """One of the two, your primary or your follower."""

    def __init__(self, role, port, peer, journal, **more):
        super().__init__(role, port, peer, journal, stdin=subprocess.DEVNULL, **more)
        self.port, self.role = port, role
        self.opens(port)

    def client(self):
        return Client(self.port)

    def ask(self, *requests):
        """Asks over a new connection. The answer to the last request."""
        with self.client() as c:
            return c.ask(*requests)

    def comes_to(self, request, answer):
        """Waits until this request is answered like this."""
        last = []

        def there():
            last[:] = [self.ask(request)]
            return last[0] == answer

        until(there, lambda: f"The {self.role} still answers {request!r} with {last[0]!r} and not with {answer!r}.")


class Relay:
    """Lies between the two. It can hold back what goes one way, and break the connection."""

    def __init__(self, port):
        self.us, self.to = Listener(), port
        self.port = self.us.port
        self.held = set()  # "updates" on their way to the follower, "confirmations" on their way to the primary
        self.most = None  # so many bytes still go to the follower before the connection breaks
        self.pairs, self.over, self.lock = [], False, threading.Lock()
        self.thread = threading.Thread(target=self.work, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.over = True
        self.thread.join()
        self.cut()
        self.us.s.close()

    def hold(self, *ways):
        """From now on nothing goes these ways. What was held back on the others goes on."""
        with self.lock:
            self.held = set(ways)

    def cut(self):
        with self.lock:
            for pair in self.pairs:
                for s in pair:
                    s.close()
            self.pairs = []

    def work(self):
        while not self.over:
            with self.lock:
                ways = [(a, b, name, p) for p in self.pairs for a, b, name in ((p[0], p[1], "confirmations"), (p[1], p[0], "updates")) if name not in self.held]
            try:
                ready = select.select([self.us.s, *(way[0] for way in ways)], [], [], 0.005)[0]
            except (OSError, ValueError):
                continue  # cut meanwhile
            if self.us.s in ready:
                follower = self.us.s.accept()[0]
                primary = socket.socket()
                try:
                    primary.connect(("127.0.0.1", self.to))
                    with self.lock:
                        self.pairs.append((follower, primary))
                except OSError:
                    follower.close()
                    primary.close()
            for way in ways:
                if way[0] in ready:
                    self.pass_on(*way)

    def pass_on(self, a, b, name, pair):
        with self.lock:
            if pair not in self.pairs or name in self.held:
                return
            try:
                data = a.recv(65536)
                if name == "updates" and self.most is not None:
                    data = data[: self.most]
                    self.most -= len(data)
                b.sendall(data)
            except OSError:
                data = b""
            if not data or self.most == 0:
                self.most = None
                self.pairs.remove(pair)
                for s in pair:
                    s.close()


class Pair:
    """Both copies with the relay between them. Each can be killed and started again."""

    def __init__(self, folder):
        self.folder, self.peer = folder, free_port()
        self.ports = {"primary": free_port(), "follower": free_port()}
        self.relay = Relay(self.peer)
        self.running = {}

    def __enter__(self):
        self.relay.__enter__()
        return self

    def __exit__(self, *_):
        for role in list(self.running):
            self.kill(role)
        self.relay.__exit__()

    def start(self, role):
        peer = self.peer if role == "primary" else self.relay.port
        self.running[role] = Copy(role, self.ports[role], peer, self.folder / role)
        return self.running[role]

    def kill(self, role):
        self.running.pop(role).__exit__()


@pytest.fixture
def pair(tmp_path):
    with Pair(tmp_path) as p:
        yield p


@pytest.fixture
def primary(tmp_path):
    """A primary whose follower never comes."""
    with Copy("primary", free_port(), free_port(), tmp_path / "journal") as p:
        yield p


# The primary alone


def test_every_update_gets_the_next_position(primary):
    with primary.client() as c:
        assert [c.ask(r) for r in ("ana 1 put a 1", "ana 2 put b 2", "ben 1 delete a", "ben 2 delete nothing")] == ["1", "2", "3", "4"]


def test_get_finds_what_the_updates_have_left(primary):
    with primary.client() as c:
        assert c.ask("get colour") == "none"
        assert c.ask("ana 1 put colour dark blue", "get colour") == "value dark blue"
        assert c.ask("ana 2 put colour red", "get colour") == "value red"
        assert c.ask("ana 3 put size 7", "ana 4 delete colour", "get colour") == "none"
        assert c.ask("get size") == "value 7"


def test_a_retry_gets_the_same_answer_and_changes_nothing(primary):
    assert primary.ask("ana 7 put colour blue") == "1"
    assert primary.ask("ben 1 put colour red") == "2"
    assert primary.ask("ana 7 put colour blue") == "1"
    assert primary.ask("get colour") == "value red"
    assert primary.ask("ben 2 put colour green") == "3"


def test_a_number_that_was_used_for_something_else_is_refused(primary):
    with primary.client() as c:
        assert c.ask("ana 7 put a 1", "ana 7 put a 2") == "refused"
        assert c.ask("ana 7 delete a") == "refused"
        assert c.ask("ana 6 put a 3") == "refused"
        assert c.ask("get a") == "value 1"
        assert c.ask("ana 8 put a 4") == "2"


def test_a_line_that_is_no_request_is_refused(primary):
    with primary.client() as c:
        for line in ("hello", "ana seven put a 1", "ana 1 take a", "ana 1 put a", ""):
            assert c.ask(line) == "refused", f"was the answer to {line!r}"
        assert c.ask("ana 1 put a 1") == "1"


def test_requests_come_in_pieces_and_many_at_once(primary):
    with primary.client() as c:
        for piece in ("ana 1 pu", "t a", " 1\nget", " a\nana 2 delete a\nget a\nsta"):
            c.line.send(piece.encode())
            time.sleep(0.005)
        assert [c.answer() for _ in range(4)] == ["1", "value 1", "2", "none"]
        assert c.ask("tus") == "stored 2 follower 0"


def test_a_client_that_says_nothing_holds_nobody_up(primary):
    with primary.client(), primary.client() as slow, primary.client() as c:
        slow.line.send(b"ana 1 put a")
        assert c.ask("ben 1 put a 1") == "1"
        assert primary.ask("get a") == "value 1"
        assert slow.ask(" 2") == "2"
        assert c.ask("get a") == "value 2"


def test_an_update_is_saved_before_it_is_answered(tmp_path):
    disk = SlowDisk(tmp_path)
    with Copy("primary", free_port(), free_port(), tmp_path / "journal", env=disk.env) as p, p.client() as c:
        for n in range(1, 4):
            before = disk.times()
            assert c.ask(f"ana {n} put a {n}") == str(n)
            assert disk.times() > before, f"calls of fsync or fdatasync had returned when update {n} was answered"


def test_after_a_restart_values_and_answers_are_still_known(pair):
    p = pair.start("primary")
    assert p.ask("ana 1 put a 1", "ana 2 put b 2", "ana 3 delete a", "ben 5 put c 3") == "4"
    pair.kill("primary")
    with pair.start("primary").client() as c:
        assert [c.ask(f"get {k}") for k in "abc"] == ["none", "value 2", "value 3"]
        assert c.ask("ana 3 delete a") == "3"
        assert c.ask("ben 5 put c 3") == "4"
        assert c.ask("ben 5 put c 4") == "refused"
        assert c.ask("ben 6 put c 4") == "5"


def test_an_update_whose_answer_was_lost_happens_once(pair):
    p = pair.start("primary")
    with p.client() as c:
        c.send("ana 1 put a 1")
        p.comes_to("get a", "value 1")
    assert p.ask("ben 1 put a 2") == "2"
    pair.kill("primary")
    p = pair.start("primary")
    assert p.ask("ana 1 put a 1") == "1"
    assert p.ask("get a") == "value 2"


# Both copies


def test_the_follower_becomes_the_same(pair):
    p, f = pair.start("primary"), pair.start("follower")
    assert p.ask("ana 1 put a 1", "ana 2 put colour dark blue", "ana 3 put b 3", "ana 4 delete a") == "4"
    f.comes_to("status", "stored 4")
    p.comes_to("status", "stored 4 follower 4")
    f.comes_to("get b", "value 3")
    assert [f.ask(f"get {k}") for k in ("a", "colour")] == ["none", "value dark blue"]


def test_a_follower_that_comes_later_gets_everything(pair):
    p = pair.start("primary")
    p.ask(*(f"ana {n} put key{n % 7} {n}" for n in range(1, 51)))
    assert p.ask("status") == "stored 50 follower 0"
    f = pair.start("follower")
    f.comes_to("status", "stored 50")
    f.comes_to("get key1", "value 50")
    assert [f.ask(f"get key{k}") for k in (0, 2)] == ["value 49", "value 44"]
    p.comes_to("status", "stored 50 follower 50")


def test_the_follower_refuses_updates(pair):
    p, f = pair.start("primary"), pair.start("follower")
    p.ask("ana 1 put a 1")
    f.comes_to("get a", "value 1")
    assert f.ask("ana 1 put a 1") == "refused"
    assert f.ask("ana 2 put a 2") == "refused"
    assert f.ask("get a") == "value 1"


def test_the_primary_goes_on_while_the_follower_is_behind(pair):
    p, f = pair.start("primary"), pair.start("follower")
    p.ask("ana 1 put a old")
    p.comes_to("status", "stored 1 follower 1")
    f.comes_to("get a", "value old")
    pair.relay.hold("updates")
    assert p.ask("ana 2 put a new", "ana 3 put b 1", "status") == "stored 3 follower 1"
    assert p.ask("get a") == "value new"
    assert f.ask("get a") == "value old"
    pair.relay.hold()
    f.comes_to("get b", "value 1")
    assert f.ask("get a") == "value new"
    p.comes_to("status", "stored 3 follower 3")


def test_an_update_whose_confirmation_was_lost_is_stored_once(pair):
    p, f = pair.start("primary"), pair.start("follower")
    p.ask("ana 1 put a 1")
    p.comes_to("status", "stored 1 follower 1")
    pair.relay.hold("confirmations")
    p.ask("ana 2 put a 2")
    f.comes_to("status", "stored 2")
    assert p.ask("status") == "stored 2 follower 1"
    pair.relay.cut()
    pair.relay.hold()
    p.comes_to("status", "stored 2 follower 2")
    assert f.ask("status") == "stored 2"
    p.ask("ana 3 put a 3")
    f.comes_to("get a", "value 3")
    assert f.ask("status") == "stored 3"


def test_a_retry_after_everything_broke_is_one_update_in_both_copies(pair):
    p, f = pair.start("primary"), pair.start("follower")
    with p.client() as c:
        c.send("ana 1 put a 1")  # nobody reads the answer
        f.comes_to("status", "stored 1")
    pair.relay.cut()
    pair.kill("primary")
    p = pair.start("primary")
    assert p.ask("ana 1 put a 1") == "1"
    p.comes_to("status", "stored 1 follower 1")
    assert f.ask("status") == "stored 1"


def test_a_connection_that_breaks_in_the_middle_of_an_update_loses_nothing(pair):
    p, f = pair.start("primary"), pair.start("follower")
    f.comes_to("status", "stored 0")
    count = 0
    for most in (1, 3, 7, 12, 20, 33, 60):
        pair.relay.most = most
        p.ask(*(f"ana {n} put key{n % 5} {n}" for n in range(count + 1, count + 6)))
        count += 5
        f.comes_to("status", f"stored {count}")
        f.comes_to(f"get key{count % 5}", f"value {count}")
        assert [f.ask(f"get key{n % 5}") for n in range(count - 4, count + 1)] == [f"value {n}" for n in range(count - 4, count + 1)]


def test_the_follower_keeps_its_copy_without_the_primary(pair):
    p, f = pair.start("primary"), pair.start("follower")
    p.ask("ana 1 put a 1", "ana 2 put b 2", "ana 3 delete a")
    f.comes_to("status", "stored 3")
    pair.kill("primary")
    assert f.ask("get b") == "value 2"
    pair.kill("follower")
    f = pair.start("follower")
    assert [f.ask(r) for r in ("status", "get a", "get b")] == ["stored 3", "none", "value 2"]
    p = pair.start("primary")
    p.ask("ana 4 put c 3")
    f.comes_to("status", "stored 4")
    p.comes_to("status", "stored 4 follower 4")


def test_the_follower_waits_a_moment_before_it_tries_again(tmp_path):
    with Listener() as us, Copy("follower", free_port(), us.port, tmp_path / "journal"):
        us.accept().s.close()
        first = time.monotonic()
        for _ in range(4):
            us.accept().s.close()
        assert time.monotonic() - first > 0.2, "seconds passed until your follower had connected four more times"


def test_whoever_is_killed_every_update_happens_once_in_both(pair):
    dice = random.Random(5)
    values, last = {}, {"ana": 0, "ben": 0}
    pair.start("primary"), pair.start("follower")
    for position in range(1, 61):
        client, key = dice.choice(["ana", "ben"]), f"key{dice.randrange(6)}"
        last[client] += 1
        value = None if dice.random() < 0.25 else str(position)
        update = f"{client} {last[client]} " + (f"put {key} {value}" if value else f"delete {key}")
        values[key] = value
        trouble = dice.choice(["primary", "follower", "relay", None, None])
        if trouble == "primary":
            with pair.running["primary"].client() as c:
                c.send(update)
                time.sleep(dice.random() * 0.002)
                pair.kill("primary")
            pair.start("primary")
        elif trouble == "follower":
            pair.kill("follower")
            pair.start("follower")
        elif trouble == "relay":
            pair.relay.cut()
        assert pair.running["primary"].ask(update) == str(position)
    p, f = pair.running["primary"], pair.running["follower"]
    f.comes_to("status", "stored 60")
    p.comes_to("status", "stored 60 follower 60")
    f.comes_to(f"get {key}", f"value {value}" if value else "none")
    for k, v in values.items():
        assert p.ask(f"get {k}") == (f"value {v}" if v else "none"), f"is what the primary has for {k}"
        assert f.ask(f"get {k}") == (f"value {v}" if v else "none"), f"is what the follower has for {k}"
