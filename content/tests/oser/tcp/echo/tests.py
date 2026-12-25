import subprocess
from contextlib import contextmanager

import pytest
from serving import Listener, Program, connect, free_port, run, same, stingy


@contextmanager
def server(env=None):
    port = free_port()
    with Program("server", port, env=env).opens(port):
        yield port


def client(listener, text, env=None):
    """Your client with this input, talking to a server of ours."""
    p = Program("client", "127.0.0.1", listener.port, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.p.stdin.write(text)
    p.p.stdin.close()
    return p


def said(p):
    status = p.status()
    return p.p.stdout.read(), status


def test_red_and_blue_come_back_as_redblue():
    with server() as port, connect(port) as line:
        line.send(b"red")
        line.send(b"blue")
        assert line.receive(7) == b"redblue"


def test_an_answer_comes_before_more_is_sent():
    with server() as port, connect(port) as line:
        for word in (b"a", b"bc", b"def"):
            line.send(word)
            assert line.receive(len(word)) == word


def test_every_byte_counts_also_zeros():
    with server() as port, connect(port) as line:
        line.send(bytes(range(256)))
        assert line.receive(256) == bytes(range(256))


def test_when_the_client_is_done_it_still_gets_the_rest():
    with server() as port, connect(port) as line:
        line.send(b"redblue")
        line.finish()
        assert line.rest() == b"redblue"


def test_the_next_client_is_served_too():
    with server() as port:
        for word in (b"first", b"second", b"third"):
            with connect(port) as line:
                line.send(word)
                line.finish()
                assert line.rest() == word


def test_a_client_that_breaks_off_does_not_end_the_server():
    with server() as port:
        for _ in range(3):
            line = connect(port)
            line.send(b"x" * 50000)
            line.reset()
        with connect(port) as line:
            line.send(b"still there")
            assert line.receive(11) == b"still there"


def test_more_than_a_small_buffer_through_the_server():
    data = bytes(i * 7 % 251 for i in range(20000))
    with server() as port, connect(port) as line:
        for i in range(0, len(data), 5000):
            line.send(data[i : i + 5000])
            same(line.receive(5000), data[i : i + 5000])


def test_the_server_when_only_a_few_bytes_go_at_a_time():
    data = bytes(range(256)) * 4
    with server(stingy()) as port, connect(port) as line:
        line.send(data)
        line.finish()
        same(line.rest(), data)


def test_your_client_and_your_server():
    with server() as port:
        r = run("client", "127.0.0.1", port, input=b"redblue")
        assert (r.stdout, r.returncode) == (b"same\n", 0)


def test_the_client_when_the_answer_comes_in_pieces():
    with Listener() as listener, client(listener, b"redblue") as p, listener.accept() as line:
        assert line.receive(7) == b"redblue"
        line.send_slowly(b"redblue")
        assert said(p) == (b"same\n", 0), "the server keeps the connection open"


@pytest.mark.parametrize("answer", [b"redblux", b"Redblue"], ids=["the_last", "the_first"])
def test_the_client_notices_a_byte_that_changed(answer):
    with Listener() as listener, client(listener, b"redblue") as p, listener.accept() as line:
        line.receive(7)
        line.send(answer)
        assert said(p) == (b"different\n", 0)


def test_the_client_notices_a_change_after_a_zero():
    with Listener() as listener, client(listener, b"red\0blue") as p, listener.accept() as line:
        line.receive(8)
        line.send(b"red\0blux")
        assert said(p) == (b"different\n", 0)


def test_the_client_when_only_a_few_bytes_go_at_a_time():
    data = bytes(range(256)) * 15
    with Listener() as listener, client(listener, data, stingy()) as p, listener.accept() as line:
        same(line.receive(len(data)), data)
        line.send(data)
        assert said(p) == (b"same\n", 0)


def test_a_connection_that_ends_too_early():
    with Listener() as listener, client(listener, b"redblue") as p:
        with listener.accept() as line:
            line.receive(7)
            line.send(b"red")
            line.finish()
            assert said(p) == (b"", 1)


def test_nobody_answers():
    r = run("client", "127.0.0.1", free_port(), input=b"redblue")
    assert (r.stdout, r.returncode) == (b"", 1)
    assert r.stderr != b""
