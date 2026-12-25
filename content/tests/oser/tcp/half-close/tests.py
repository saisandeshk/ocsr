import socket
import subprocess
from contextlib import contextmanager

import pytest
from serving import Listener, Program, connect, free_port, preload, run, same, stingy

PHOTO = bytes(i * i % 251 for i in range(700))


@contextmanager
def receiver(env=None):
    port = free_port()
    with Program("receiver", port, env=env).opens(port):
        yield port


@pytest.fixture
def sender(tmp_path):
    """Your sender with a file of these bytes, talking to a receiver of ours."""

    def start(listener, data, host="127.0.0.1", env=None):
        (tmp_path / "photo").write_bytes(data)
        return Program("sender", host, listener.port, tmp_path / "photo", env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    return start


def said(p):
    status = p.status()
    return p.p.stdout.read(), status


def test_the_file_arrives_and_the_answer_is_printed(sender):
    with Listener() as listener, sender(listener, PHOTO) as p, listener.accept() as line:
        same(line.rest(), PHOTO)  # the sender has closed its side, or this would not end
        line.send(b"received 700\n")
        line.finish()
        assert said(p) == (b"received 700\n", 0)


def test_the_answer_may_come_in_pieces(sender):
    with Listener() as listener, sender(listener, PHOTO) as p, listener.accept() as line:
        line.rest()
        line.send_slowly(b"received 700\n", pause=0.005)
        assert p.is_running(), "the receiver could still say more"
        line.finish()
        assert said(p) == (b"received 700\n", 0)


def test_an_empty_file(sender):
    with Listener() as listener, sender(listener, b"") as p, listener.accept() as line:
        assert line.rest() == b""
        line.send(b"received 0\n")
        line.finish()
        assert said(p) == (b"received 0\n", 0)


def test_a_file_of_three_megabytes(sender):
    data = PHOTO * 4300
    with Listener() as listener, sender(listener, data) as p, listener.accept() as line:
        same(line.rest(), data)
        line.send(b"thanks\n")
        line.finish()
        assert said(p) == (b"thanks\n", 0)


def test_the_sender_when_only_a_few_bytes_go_at_a_time(sender):
    with Listener() as listener, sender(listener, PHOTO, env=stingy()) as p, listener.accept() as line:
        same(line.rest(), PHOTO)
        line.send(b"received 700\n")
        line.finish()
        assert said(p) == (b"received 700\n", 0)


def reachable(host):
    try:
        with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET) as s:
            s.bind((host, 0))
        return host in {a[4][0] for a in socket.getaddrinfo("localhost", 1)}
    except OSError:
        return False


@pytest.mark.parametrize("host", [h for h in ("127.0.0.1", "::1") if reachable(h)])
def test_localhost_wherever_the_receiver_listens(sender, host):
    """A receiver at only one of the addresses that the name may have."""
    with Listener(host) as listener, sender(listener, PHOTO, host="localhost") as p, listener.accept() as line:
        same(line.rest(), PHOTO)
        line.send(b"received 700\n")
        line.finish()
        assert said(p) == (b"received 700\n", 0)


# One name with two addresses: nobody listens at the first.
SEVERAL = r"""
#include <netdb.h>
#include <string.h>
int getaddrinfo(const char *name, const char *service, const struct addrinfo *hints, struct addrinfo **all)
{
    REAL(getaddrinfo); struct addrinfo wanted = { .ai_socktype = SOCK_STREAM };
    if (!name || strcmp(name, "several.test")) return real(name, service, hints, all);
    int wrong = real("127.0.0.3", service, &wanted, all);
    return wrong ? wrong : real("127.0.0.1", service, &wanted, &(*all)->ai_next);
}
"""


def test_a_name_with_two_addresses_of_which_one_answers(sender):
    with Listener() as listener, sender(listener, PHOTO, host="several.test", env=preload("several", SEVERAL)) as p:
        with listener.accept() as line:
            same(line.rest(), PHOTO)
            line.send(b"received 700\n")
        assert said(p) == (b"received 700\n", 0)


def test_a_connection_that_ends_without_an_answer(sender):
    with Listener() as listener, sender(listener, PHOTO) as p:
        with listener.accept() as line:
            line.rest()
        assert said(p) == (b"", 1)


def test_nobody_answers(tmp_path):
    (tmp_path / "photo").write_bytes(PHOTO)
    r = run("sender", "127.0.0.1", free_port(), tmp_path / "photo")
    assert (r.stdout, r.returncode) == (b"", 1)
    assert r.stderr != b""


def test_a_file_that_is_not_there(tmp_path):
    with Listener() as listener:
        r = run("sender", "127.0.0.1", listener.port, tmp_path / "nothing")
        assert (r.stdout, r.returncode) == (b"", 1)
        assert b"nothing" in r.stderr
        listener.s.settimeout(0.05)
        with pytest.raises(TimeoutError):
            listener.s.accept()


def test_the_receiver_counts_and_answers():
    with receiver() as port, connect(port) as line:
        line.send(PHOTO)
        line.finish()
        assert line.rest() == b"received 700\n"


def test_the_receiver_does_not_answer_before_the_end():
    with receiver() as port, connect(port) as line:
        line.send(PHOTO[:300])
        assert line.is_silent()
        line.send(PHOTO[300:])
        assert line.is_silent()
        line.finish()
        assert line.rest() == b"received 700\n"


def test_one_client_after_the_other():
    with receiver() as port:
        for n in (5, 0, 300000, 1):
            with connect(port) as line:
                line.send(b"x" * n)
                line.finish()
                assert line.rest() == b"received %d\n" % n


def test_a_client_that_breaks_off_does_not_end_the_receiver():
    with receiver() as port:
        line = connect(port)
        line.send(PHOTO)
        line.reset()
        with connect(port) as line:
            line.send(b"still there")
            line.finish()
            assert line.rest() == b"received 11\n"


def test_the_receiver_when_only_a_few_bytes_go_at_a_time():
    with receiver(stingy()) as port, connect(port) as line:
        line.send(PHOTO)
        line.finish()
        assert line.rest() == b"received 700\n"
