import socket
import subprocess
import time

from serving import Listener, Program, connect, fail, free_port, run, same


def client(listener):
    return Program("client", "127.0.0.1", listener.port, stdout=subprocess.PIPE)


def test_the_server_greets_a_client_and_ends():
    port = free_port()
    with Program("server", port).opens(port) as server, connect(port) as line:
        assert line.rest() == b"hello\n"
        assert server.status() == 0


def test_the_client_prints_what_it_receives():
    with Listener() as listener, client(listener) as p:
        with listener.accept() as line:
            line.send(b"good morning\n")
        assert p.p.stdout.read() == b"good morning\n"
        assert p.status() == 0


def test_both_of_them_together():
    port = free_port()
    with Program("server", port).opens(port) as server:
        r = run("client", "127.0.0.1", port)
        assert r.stdout == b"hello\n"
        assert (r.returncode, server.status()) == (0, 0)


def test_a_greeting_that_comes_in_pieces():
    with Listener() as listener, client(listener) as p:
        with listener.accept() as line:
            line.send_slowly(b"one byte at a time\n", pause=0.005)
        assert p.p.stdout.read() == b"one byte at a time\n"


def test_a_greeting_longer_than_any_buffer():
    greeting = b"".join(b"%d\n" % i for i in range(50000))
    with Listener() as listener, client(listener) as p:
        with listener.accept() as line:
            line.send(greeting)
        same(p.p.stdout.read(), greeting)


def test_bytes_that_are_no_text():
    with Listener() as listener, client(listener) as p:
        with listener.accept() as line:
            line.send(b"a\0b\xff\0")
        assert p.p.stdout.read() == b"a\0b\xff\0"


def test_the_client_waits_until_the_connection_is_closed():
    with Listener() as listener, client(listener) as p, listener.accept() as line:
        line.send(b"hello\n")
        time.sleep(0.05)
        assert p.is_running(), "more could still come"


def test_the_server_starts_again_on_the_same_port():
    port = free_port()
    for _ in range(3):
        with Program("server", port).opens(port), connect(port) as line:
            assert line.rest() == b"hello\n"


def test_the_server_is_only_reached_over_loopback():
    port = free_port()
    with Program("server", port).opens(port):
        with socket.socket() as s:
            s.settimeout(1)
            if s.connect_ex(("127.0.0.2", port)) == 0:
                fail("The server also answers at 127.0.0.2, so it listens at every address of this machine.")


def test_nobody_answers():
    r = run("client", "127.0.0.1", free_port())
    assert r.returncode == 1
    assert r.stdout == b""
    assert r.stderr != b""


def test_a_port_that_is_taken():
    with Listener() as listener:
        r = run("server", listener.port)
        assert r.returncode == 1
        assert r.stderr != b""
