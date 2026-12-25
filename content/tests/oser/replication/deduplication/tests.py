import json
import os
import random
import select
import subprocess
import time

import pytest

PROGRAM = json.loads(os.environ["PROGRAM"])


class Service:
    """Your program, running on the state in one folder."""

    def __init__(self, folder, start=10):
        self.p = subprocess.Popen([*PROGRAM, "state", str(start)], cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        self.rest = b""

    def send(self, request):
        self.p.stdin.write(request.encode() + b"\n")

    def answer(self, within=5):
        """The next line it writes, or None when none comes."""
        end = time.monotonic() + within
        while b"\n" not in self.rest:
            if not select.select([self.p.stdout], [], [], max(0, end - time.monotonic()))[0]:
                return None
            piece = os.read(self.p.stdout.fileno(), 4096)
            if not piece:
                return None
            self.rest += piece
        line, _, self.rest = self.rest.partition(b"\n")
        return line.decode()

    def ask(self, request):
        self.send(request)
        said = self.answer()
        assert said is not None, f"no answer to {request!r}"
        return said

    def kill(self):
        self.p.kill()
        self.p.wait()
        self.p.stdin.close()
        self.p.stdout.close()


@pytest.fixture
def start(tmp_path):
    all_ = []

    def begin(value=10):
        for s in all_:
            if s.p.returncode is None:
                s.kill()
        all_.append(Service(tmp_path, value))
        return all_[-1]

    yield begin
    for s in all_:
        if s.p.returncode is None:
            s.kill()


def test_the_same_request_again_adds_nothing(start):
    s = start()
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ana 7 3") == "13"


def test_a_new_request_changes_the_value(start):
    s = start()
    assert [s.ask(r) for r in ("ana 7 3", "ana 8 1", "ana 20 -4")] == ["13", "14", "10"]


def test_after_a_restart_the_answer_is_still_known(start):
    start().ask("ana 7 3")
    s = start()
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ana 8 2") == "15"
    assert start().ask("ana 8 2") == "15"


def test_the_same_number_of_two_clients_is_two_requests(start):
    s = start()
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ben 7 3") == "16"
    s = start()
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ben 7 3") == "16"
    assert s.ask("ben 8 1") == "17"


def test_the_answer_is_the_one_of_then_and_not_of_now(start):
    s = start()
    s.ask("ana 1 5")
    s.ask("ben 1 5")
    assert s.ask("ana 1 5") == "15"
    assert start().ask("ana 1 5") == "15"


def test_a_number_with_another_amount_is_refused(start):
    s = start()
    s.ask("ana 7 3")
    assert s.ask("ana 7 4") == "refused"
    assert start().ask("ana 7 4") == "refused"
    s = start()
    assert s.ask("ana 7 3") == "13"
    assert s.ask("ana 8 1") == "14"


def test_an_old_number_is_refused(start):
    s = start()
    s.ask("ana 7 3")
    s.ask("ana 8 1")
    assert s.ask("ana 7 3") == "refused"
    assert s.ask("ana 0 1") == "refused"
    assert s.ask("ana 9 1") == "15"


def test_the_first_value_counts_only_once(start):
    start(10).ask("ana 7 3")
    assert start(500).ask("ana 8 1") == "14"


def test_every_answer_comes_right_away(start):
    s = start()
    for n in range(20):
        assert s.ask(f"ana {n} 1") == str(11 + n)


def test_a_lost_answer_does_not_add_twice(start):
    s = start()
    s.send("ana 7 3")
    time.sleep(0.05)
    s.kill()  # nobody has read the answer
    assert start().ask("ana 7 3") == "13"


def test_killed_at_any_moment_it_counts_every_request_once(start):
    dice = random.Random(4)
    value, s = 10, start()
    for n in range(80):
        client, amount = dice.choice(["ana", "ben", "cleo"]), dice.randint(-5, 9)
        value += amount
        request = f"{client} {n} {amount}"
        for _ in range(dice.randrange(3)):
            s.send(request)
            time.sleep(dice.random() * 0.003)
            s = start()
        assert s.ask(request) == str(value), f"after request {n}"
