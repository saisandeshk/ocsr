import random
import subprocess
import time
from contextlib import contextmanager

import pytest
from serving import Mailbox, Program, Relay, fail, free_port, run, same, socket, until


def content(size):
    return random.Random(size).randbytes(size)


def chunk(transfer, number, data, kind=b"D"):
    return kind + transfer.to_bytes(4, "big") + number.to_bytes(4, "big") + len(data).to_bytes(2, "big") + data


def acknowledgement(datagram):
    return b"A" + datagram[1:9] + b"\0\0"


def number(datagram):
    return int.from_bytes(datagram[5:9], "big")


@contextmanager
def receiver(copy):
    port = free_port(socket.SOCK_DGRAM)
    with Program("urecv", port, copy).opens(port, "udp") as p:
        yield p, port


@contextmanager
def sender(box, folder, data):
    """Your usend with this file, and us in the place of urecv."""
    (folder / "original").write_bytes(data)
    with Program("usend", "127.0.0.1", box.port, folder / "original", stderr=subprocess.PIPE) as p:
        yield p


def take(box, n):
    """The first n different chunks that come, by number, and the port they are from."""
    got = {}
    for _ in range(4 * n):  # each at most four times
        data, port = box.receive(f"No more chunks came after these: {sorted(got) or 'none'}")
        got.setdefault(number(data), data)
        if len(got) == n:
            return got, port
    fail(f"Only these chunks came: {sorted(got)}")


def comes(box, seconds=0.03):
    """The numbers of the chunks that come in this time."""
    end, got = time.monotonic() + seconds, set()
    while (left := end - time.monotonic()) > 0:
        if not box.is_empty(left):
            got.add(number(box.receive()[0]))
    return got


def transfer(folder, data, there=None, back=None):
    """Sends a file with your two programs. What happens on the way is up to these functions."""
    original, copy = folder / "original", folder / "copy"
    original.write_bytes(data)
    ways = {name: way for name, way in (("there", there), ("back", back)) if way}
    with receiver(copy) as (_, port), Relay(port, **ways) as relay:
        r = run("usend", "127.0.0.1", relay.port, original, within=3)
        if r.returncode:
            fail(f"usend ended with status {r.returncode}: {r.stderr.decode(errors='replace').strip()}")
        same(copy.read_bytes(), data)


@pytest.mark.parametrize("size", [5, 1023, 1024, 1025, 100000], ids=lambda n: f"{n} bytes")
def test_a_file_arrives(tmp_path, size):
    transfer(tmp_path, content(size))


def test_an_empty_file_arrives(tmp_path):
    transfer(tmp_path, b"")


def test_what_the_datagrams_say(tmp_path):
    with Mailbox() as box, sender(box, tmp_path, b"x" * 1024 + b"yz") as p:
        got, port = take(box, 2)
        assert got[1][:1] == b"D"
        assert got[1][5:] == b"\0\0\0\1\4\0" + b"x" * 1024
        assert got[2] == b"D" + got[1][1:5] + b"\0\0\0\2\0\2yz"
        for data in got.values():
            box.send(acknowledgement(data), port)
        assert p.status() == 0


def test_a_full_chunk_is_not_the_last(tmp_path):
    with Mailbox() as box, sender(box, tmp_path, b"x" * 1024):
        got, _ = take(box, 2)
        assert got[2][5:] == b"\0\0\0\2\0\0"


def test_chunk_2_and_the_last_acknowledgement_are_lost_and_an_old_one_arrives(tmp_path):
    lost = []

    def there(data, _):
        if number(data) == 2 and not lost:
            lost.append(2)
            return []
        return [data]

    def back(data, _):
        old = chunk(int.from_bytes(data[1:5], "big") ^ 1, 2, b"", b"A")
        if number(data) == 5 and 5 not in lost:
            lost.append(5)
            return [old]
        return [old, data]

    transfer(tmp_path, content(4500), there, back)
    assert sorted(lost) == [2, 5]


def test_much_is_lost_both_ways(tmp_path):
    def loses_the_first_for_every(k):
        seen = set()

        def way(data, _):
            n = number(data)
            if n % k == 0 and n not in seen:
                seen.add(n)
                return []
            return [data]

        return way

    transfer(tmp_path, content(12000), loses_the_first_for_every(3), loses_the_first_for_every(2))


def test_datagrams_that_overtake_each_other_or_come_twice(tmp_path):
    def mixed():
        behind = []

        def way(data, n):
            if n % 4 == 1:
                behind.append(data)
                return []
            out = [data, *behind, data]
            behind.clear()
            return out

        return way

    transfer(tmp_path, content(30000), mixed(), mixed())


def test_no_more_than_8_chunks_are_under_way(tmp_path):
    with Mailbox() as box, sender(box, tmp_path, content(20000)):
        got, port = take(box, 8)
        assert sorted(got) == list(range(1, 9))
        assert 9 not in comes(box), "a ninth chunk was sent before the first was acknowledged"
        for i in range(2, 9):
            box.send(acknowledgement(got[i]), port)
        assert 9 not in comes(box), "chunk 9 was sent while 1 is missing"
        box.send(acknowledgement(got[1]), port)
        until(lambda: 16 in comes(box), "Chunks 9 to 16 did not come when the first 8 were acknowledged.")
        assert 17 not in comes(box), "a chunk was sent that is 8 above a missing one"


def test_only_the_missing_chunk_is_sent_again(tmp_path):
    with Mailbox() as box, sender(box, tmp_path, content(5000)) as p:
        got, port = take(box, 5)
        for i in (1, 2, 4, 5):
            box.send(acknowledgement(got[i]), port)
        for _ in range(2):
            again, _ = box.receive("Chunk 3 was not sent again.")
            assert number(again) == 3
            assert again == got[3]
        box.send(acknowledgement(got[3]), port)
        assert p.status() == 0


def test_acknowledgements_that_are_not_for_us(tmp_path):
    with Mailbox() as box, Mailbox() as stranger, sender(box, tmp_path, b"small") as p:
        data, port = box.receive()
        other = int.from_bytes(data[1:5], "big") ^ 0x01000000
        box.send(chunk(other, 1, b"", b"A"), port)
        box.send(data, port)
        box.send(b"A", port)
        stranger.send(acknowledgement(data), port)
        assert box.receive("The chunk was not sent again.")[0] == data
        box.send(acknowledgement(data), port)
        assert p.status() == 0


def test_usend_gives_up_when_nobody_answers(tmp_path):
    with Mailbox() as box, sender(box, tmp_path, b"small") as p:
        for _ in range(4):
            box.receive("The chunk was sent only a few times.")
        assert p.status(within=2) == 1
        assert p.p.stderr.read() != b""
        assert box.is_empty(0.01), "there was a fifth attempt"


def test_urecv_holds_chunks_until_the_gap_is_filled(tmp_path):
    parts = [content(1024), b"b" * 1024, b"c" * 10]
    with receiver(tmp_path / "copy") as (_, port), Mailbox() as box:
        for n in (3, 2, 2, 1):
            box.send(chunk(7, n, parts[n - 1]), port)
            assert box.receive(f"Chunk {n} was not acknowledged.")[0] == chunk(7, n, b"", b"A")
        same((tmp_path / "copy").read_bytes(), b"".join(parts))


def test_urecv_refuses_what_it_cannot_use(tmp_path):
    with receiver(tmp_path / "copy") as (_, port), Mailbox() as box, Mailbox() as stranger:
        long = chunk(7, 1, b"x" * 1025)
        for wrong in (b"", b"D\0\0", long, chunk(7, 1, b"cut off")[:-1], chunk(7, 1, b"more") + b"!", chunk(7, 0, b"zero"), chunk(7, 1, b"no", b"A"), chunk(7, 9, b"too far")):
            box.send(wrong, port)
        assert box.is_empty(), "it was acknowledged"
        box.send(chunk(7, 1, b"1" * 1024), port)
        assert box.receive()[0] == chunk(7, 1, b"", b"A")
        box.send(chunk(8, 2, b"of another transfer"), port)
        stranger.send(chunk(7, 2, b"of somebody else"), port)
        box.send(chunk(7, 10, b"too far"), port)
        assert box.is_empty() and stranger.is_empty(), "it was acknowledged"
        box.send(chunk(7, 2, b"2"), port)
        assert box.receive()[0] == chunk(7, 2, b"", b"A")
        same((tmp_path / "copy").read_bytes(), b"1" * 1024 + b"2")


def test_urecv_still_answers_after_the_end(tmp_path):
    with receiver(tmp_path / "copy") as (p, port), Mailbox() as box:
        for wait in (0, 0, 0.55, 0.55):
            time.sleep(wait)
            box.send(chunk(7, 1, b"all of it"), port)
            assert box.receive("The repeated last chunk was not acknowledged.")[0] == chunk(7, 1, b"", b"A")
        assert p.is_running()
        assert p.status(within=2) == 0
        assert (tmp_path / "copy").read_bytes() == b"all of it"


def test_a_transfer_that_breaks_off(tmp_path):
    with receiver(tmp_path / "copy") as (p, port), Mailbox() as box:
        box.send(chunk(7, 1, b"x" * 1024), port)
        box.receive()
        assert p.status(within=2) == 1


def test_files_that_cannot_be_opened(tmp_path):
    for args in (("usend", "127.0.0.1", 9, tmp_path / "none"), ("urecv", free_port(socket.SOCK_DGRAM), tmp_path / "none" / "copy")):
        r = run(*args)
        assert r.returncode == 1
        assert r.stderr != b""
