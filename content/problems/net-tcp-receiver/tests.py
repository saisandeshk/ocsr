import random

from _load import load_solution

mod = load_solution(__file__)
Receiver = mod.Receiver


def test_in_order_without_a_gap():
    r = Receiver(500, 10)
    assert r.receive(500, b"abc") == (503, 7)
    assert r.receive(503, b"de") == (505, 5)
    assert r.read(4) == b"abcd" and r.read(4) == b"e" and r.read(4) == b""
    assert r.receive(505, b"") == (505, 10)


def test_what_comes_early_waits_for_the_gap():
    r = Receiver(0, 100)
    assert r.receive(6, b"gh") == (0, 100)
    assert r.receive(3, b"d") == (0, 100)
    assert r.read(9) == b""
    assert r.receive(0, b"abc") == (4, 96)
    assert r.receive(4, b"ef") == (8, 92)
    assert r.read(99) == b"abcdefgh"


def test_the_past_and_the_future_in_one_segment():
    r = Receiver(0, 100)
    r.receive(0, b"abcd")
    assert r.receive(2, b"cdef") == (6, 94)
    assert r.receive(0, b"ab") == (6, 94)
    assert r.receive(1, b"bcdefghij") == (10, 90)
    assert r.read(99) == b"abcdefghij"


def test_nothing_is_kept_behind_the_window():
    r = Receiver(0, 4)
    assert r.receive(2, b"cdef") == (0, 4)
    assert r.receive(0, b"ab") == (4, 0)
    assert r.receive(4, b"ef") == (4, 0)
    assert r.read(3) == b"abc"
    # e and f were thrown away. Now there is room for three, and h has to wait.
    assert r.receive(4, b"efgh") == (7, 0)
    assert r.read(9) == b"defg"


def test_early_bytes_do_not_shrink_the_window():
    r = Receiver(0, 8)
    assert r.receive(4, b"efgh") == (0, 8)
    assert r.receive(0, b"ab") == (2, 6)


def test_the_numbers_go_around_the_circle():
    top = 2**32
    r = Receiver(top - 3, 100)
    assert r.receive(1, b"efg") == (top - 3, 100)
    assert r.receive(top - 3, b"abc") == (0, 97)
    assert r.receive(top - 1, b"cd") == (4, 93)
    assert r.receive(top - 3, b"abc") == (4, 93)
    assert r.read(99) == b"abcdefg"


def test_half_a_circle_decides_about_past_and_future():
    r = Receiver(10, 100)
    # Far behind the window, and far in the past. Neither changes anything.
    assert r.receive((10 + 2**31 - 5) % 2**32, b"x") == (10, 100)
    assert r.receive((10 - 2**31) % 2**32, b"x") == (10, 100)
    assert r.read(5) == b""


def test_random_deliveries_against_the_whole_stream():
    rng = random.Random(3)
    for _ in range(60):
        stream = rng.randbytes(rng.randrange(1, 400))
        first, room = (
            rng.choice([0, 2**32 - 50, rng.getrandbits(32)]),
            rng.randint(1, 60),
        )
        r, out, arrived, acked = Receiver(first, room), b"", set(), 0
        for _ in range(100_000):
            if len(out) == len(stream):
                break
            if rng.random() < 0.3:
                out += r.read(rng.randrange(1, 20))
                assert stream.startswith(out)
            # The sender knows the last answer and sends something near it.
            a = max(0, acked + rng.randint(-15, 25))
            a = min(a, len(stream))
            b = min(len(stream), a + rng.randrange(20))
            limit = acked + room - (acked - len(out))
            arrived |= {i for i in range(a, b) if i < limit}
            while acked in arrived:
                acked += 1
            answer = r.receive((first + a) % 2**32, stream[a:b])
            assert answer == ((first + acked) % 2**32, room - (acked - len(out)))
        assert out == stream
