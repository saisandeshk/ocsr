import subprocess
import time

from serving import Mailbox, Program, free_port, run

ADDRESS = b"\xc0\x0c\0\1\0\1\0\0\0\x3c\0\4"


def ask(box, name="demo.test"):
    return Program("127.0.0.1", box.port, name, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def reply(question, *addresses, flags=b"\x81\x80"):
    """The reply to a question as your program sent it."""
    answers = b"".join(ADDRESS + bytes(map(int, a.split("."))) for a in addresses)
    return question[:2] + flags + b"\0\1" + len(addresses).to_bytes(2, "big") + b"\0\0\0\0" + question[12:] + answers


def test_the_program_prints_the_addresses():
    with Mailbox() as box, ask(box) as p:
        question, port = box.receive()
        assert question[2:] == b"\1\0\0\1\0\0\0\0\0\0\4demo\4test\0\0\1\0\1"
        box.send(reply(question, "192.0.2.10", "192.0.2.11"), port)
        assert p.p.stdout.read() == b"192.0.2.10\n192.0.2.11\n"
        assert p.status() == 0


def test_it_ignores_replies_to_other_questions():
    with Mailbox() as box, ask(box) as p:
        question, port = box.receive()
        other = bytes([question[0] ^ 1]) + question[1:]
        box.send(reply(other, "6.6.6.6"), port)
        box.send(reply(question.replace(b"demo", b"evil"), "6.6.6.6"), port)
        box.send(b"nonsense", port)
        box.send(reply(question, "192.0.2.10"), port)
        assert p.p.stdout.read() == b"192.0.2.10\n"


def test_it_ignores_replies_from_elsewhere():
    with Mailbox() as box, Mailbox() as stranger, ask(box) as p:
        question, port = box.receive()
        stranger.send(reply(question, "6.6.6.6"), port)
        time.sleep(0.02)
        box.send(reply(question, "192.0.2.10"), port)
        assert p.p.stdout.read() == b"192.0.2.10\n"


def test_it_ends_with_status_1_when_there_is_no_address():
    with Mailbox() as box, ask(box) as p:
        question, port = box.receive()
        box.send(reply(question, flags=b"\x81\x83"), port)
        assert p.status() == 1
        assert p.p.stdout.read() == b""
        assert p.p.stderr.read() != b""


def test_it_does_not_wait_for_ever():
    with Mailbox() as box, ask(box) as p:
        box.receive()
        assert p.status() == 1
        assert p.p.stdout.read() == b""
