import struct
import threading
import time
from contextlib import contextmanager

from serving import Program, connect, free_port, same, stingy


def frame(payload):
    return struct.pack(">I", len(payload)) + payload


HI = frame(b"Hi")


@contextmanager
def server(env=None):
    port = free_port()
    with Program(port, env=env).opens(port) as p:
        yield p, port


def push(line, data, most=60_000_000):
    """Sends this again and again until nothing is taken for a while. Returns every byte that went through, as a count."""
    line.s.settimeout(0.15)
    sent = 0
    while sent < most:
        try:
            sent += line.s.send(data[sent % len(data) :])
        except OSError:
            break
    return sent


def test_hi_comes_back():
    with server() as (_, port), connect(port) as line:
        line.send(HI)
        assert line.receive(6) == b"\0\0\0\2Hi"


def test_several_frames_in_one_piece():
    with server() as (_, port), connect(port) as line:
        all = frame(b"one") + frame(b"") + frame(b"three")
        line.send(all)
        assert line.receive(len(all)) == all


def test_nothing_comes_back_before_the_frame_is_complete():
    with server() as (_, port), connect(port) as line:
        line.send(HI[:5])
        assert line.is_silent(), "only 5 of 6 bytes of the frame were sent"
        line.send(HI[5:])
        assert line.receive(6) == HI


def test_a_header_split_across_writes_while_another_client_is_served():
    with server() as (_, port), connect(port) as slow, connect(port) as fast:
        for i in range(6):
            slow.send(HI[i : i + 1])
            fast.send(frame(b"%d" % i))
            assert fast.receive(5) == frame(b"%d" % i)
        assert slow.receive(6) == HI


def test_half_headers_of_two_clients_do_not_mix():
    with server() as (_, port), connect(port) as one, connect(port) as two:
        first, second = frame(b"a" * 300), frame(b"b" * 5)
        one.send(first[:3])
        time.sleep(0.01)
        two.send(second[:2])
        time.sleep(0.01)
        one.send(first[3:])
        two.send(second[2:])
        same(one.receive(304), first)
        same(two.receive(9), second)


def test_the_longest_frame():
    with server() as (_, port), connect(port) as line:
        long = frame(bytes(i % 251 for i in range(65536)))
        line.send(long)
        same(line.receive(len(long)), long)


def test_when_a_client_closes_its_side_it_gets_all_replies():
    with server() as (_, port), connect(port) as line:
        all = b"".join(frame(b"%d" % i * 1000) for i in range(100))
        line.send(all)
        line.finish()
        same(line.rest(), all)


def test_half_a_frame_at_the_end_is_dropped():
    with server() as (_, port), connect(port) as line:
        line.send(HI + HI[:5])
        line.finish()
        assert line.rest() == HI


def test_a_length_over_the_limit_ends_only_this_connection():
    with server() as (_, port), connect(port) as good:
        for header in (b"\0\1\0\1", b"\xff\xff\xff\xff"):
            with connect(port) as bad:
                bad.send(header)
                assert bad.rest() == b""
        good.send(HI)
        assert good.receive(6) == HI


def test_a_new_client_does_not_inherit_half_a_frame():
    with server() as (_, port):
        for cut in range(1, 6):
            gone = connect(port)
            gone.send(HI[:cut])
            time.sleep(0.01)
            gone.reset()
            with connect(port) as line:
                line.send(HI)
                assert line.receive(6) == HI


def test_a_client_that_does_not_read_holds_up_nobody_else():
    data = frame(b"x" * 10000)
    with server() as (p, port), connect(port, room=4096) as stalled, connect(port) as active:
        push(stalled, data)
        for _ in range(10):
            active.send(HI)
            assert active.receive(6) == HI
        assert p.busy(0.2) < 0.4, "of the time the server kept the processor busy, though nobody could go on"


def test_the_replies_that_nobody_reads_have_a_limit():
    data = frame(b"x" * 10000)
    with server() as (p, port):
        lines = [connect(port, room=4096) for _ in range(4)]
        for line in lines:
            push(line, data)
        assert p.is_running()
        assert p.memory() < 20, "megabytes are in use for four clients"
        for line in lines:
            line.s.close()


def test_when_the_client_reads_again_nothing_is_missing():
    data = b"".join(frame(b"%05d" % i * 100) for i in range(1000))
    with server() as (_, port), connect(port, room=4096) as line:
        sent = push(line, data)
        whole = sent // 504 * 504
        line.s.setsockopt(1, 8, 1 << 20)  # SO_RCVBUF: from now on we read fast
        line.finish()
        same(line.rest(), (data * (whole // len(data) + 1))[:whole])


def test_a_sender_that_never_stops_is_not_served_alone():
    data = frame(b"x" * 60000) * 10
    with server() as (_, port), connect(port) as greedy, connect(port) as modest:
        busy = True

        def drain():
            while busy:
                try:
                    greedy.s.recv(1 << 20)
                except OSError:
                    return

        def flood():
            while busy:
                try:
                    greedy.s.send(data)
                except OSError:
                    return

        threads = [threading.Thread(target=f, daemon=True) for f in (drain, flood)]
        for t in threads:
            t.start()
        time.sleep(0.05)
        for _ in range(20):
            modest.send(HI)
            assert modest.receive(6) == HI
        busy = False


def test_two_hundred_clients():
    with server() as (_, port):
        lines = [connect(port) for _ in range(200)]
        for i, line in enumerate(lines):
            line.send(frame(b"%d" % i)[:5])
        for i, line in reversed(list(enumerate(lines))):
            line.send(frame(b"%d" % i)[5:])
            line.finish()
        for i, line in enumerate(lines):
            assert line.rest() == frame(b"%d" % i)
            line.s.close()


def test_clients_that_break_off():
    with server() as (_, port):
        for _ in range(20):
            line = connect(port)
            line.send(frame(b"x" * 60000) * 3)
            line.reset()
        with connect(port) as line:
            line.send(HI)
            assert line.receive(6) == HI


def test_when_only_a_few_bytes_go_at_a_time():
    all = b"".join(frame(bytes(range(i))) for i in range(60))
    """Replies are still waiting when the client has ended."""
    with server(stingy(not_now=True)) as (_, port), connect(port) as line:
        line.send(all)
        line.finish()
        same(line.rest(), all)


def test_without_clients_that_do_something_the_server_sleeps():
    with server() as (p, port), connect(port) as line:
        line.send(HI)
        assert line.receive(6) == HI
        assert p.busy(0.2) < 0.4, "of the time the server kept the processor busy"
