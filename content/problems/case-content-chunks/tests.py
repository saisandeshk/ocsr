import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
cut, upload, download, GEAR = mod.cut, mod.upload, mod.download, mod.GEAR


def number(window):
    """The number after these bytes, computed anew as a sum."""
    return sum(GEAR[b] << i for i, b in enumerate(reversed(window))) % 2**64


def slowly(data, bits, smallest, largest):
    pieces = []
    while data:
        n = 1
        while n < len(data) and n < largest:
            if n >= smallest and number(data[:n]) >> (64 - bits) == 0:
                break
            n += 1
        pieces.append(data[:n])
        data = data[n:]
    return pieces


def test_the_pieces_are_the_data():
    data = np.random.default_rng(1).bytes(30_000)
    pieces = cut(data, 8, 50, 1000)
    assert b"".join(pieces) == data and cut(b"", 8, 50, 1000) == []
    assert (
        all(50 <= len(p) <= 1000 for p in pieces[:-1]) and 0 < len(pieces[-1]) <= 1000
    )


def test_the_cuts_follow_the_rule():
    rng = np.random.default_rng(2)
    for bits, smallest, largest in ((3, 1, 40), (4, 10, 30), (5, 70, 200), (1, 1, 3)):
        data = rng.bytes(600)
        assert cut(data, bits, smallest, largest) == slowly(
            data, bits, smallest, largest
        )


def test_the_limits_hold_for_extreme_data():
    for byte in range(0, 256, 15):
        pieces = cut(bytes([byte]) * 5000, 6, 100, 700)
        assert all(100 <= len(p) <= 700 for p in pieces[:-1])
    assert [len(p) for p in cut(b"abcdefg", 64, 3, 3)] == [3, 3, 1]


def test_the_average_length():
    data = np.random.default_rng(3).bytes(400_000)
    began = time.thread_time()
    pieces = cut(data, 9, 100, 100_000)
    assert time.thread_time() - began < 1
    assert len(data) / len(pieces) == pytest.approx(100 + 512, rel=0.1)


def test_an_insertion_is_forgotten_after_a_few_pieces():
    rng = np.random.default_rng(4)
    for place in (0, 777, 20_000):
        old = rng.bytes(60_000)
        new = old[:place] + b"xyz" + old[place:]
        a, b = cut(old, 9, 80, 5000), cut(new, 9, 80, 5000)
        assert a[-20:] == b[-20:]
        assert len(set(b) - set(a)) <= 6


def test_only_new_pieces_are_counted():
    store = {}

    def halves(data):
        return [data[i : i + 2] for i in range(0, len(data), 2)]

    names, sent = upload(store, b"ababcd", halves)
    assert len(names) == 3 and names[0] == names[1] and sent == 4 and len(store) == 2
    more, sent = upload(store, b"cdabx", halves)
    assert more[:2] == [names[2], names[0]] and sent == 1
    assert upload(store, b"cdabx", halves) == (more, 0)
    assert download(store, names) == b"ababcd" and download(store, more) == b"cdabx"


def test_the_names_come_from_the_content():
    store = {}
    names, sent = upload(store, b"hello", lambda data: [data])
    assert (
        names == [mod.name_of(b"hello")] and store == {names[0]: b"hello"} and sent == 5
    )
    with pytest.raises(KeyError):
        download({}, names)
    assert download({}, []) == b"" and upload({}, b"", lambda data: []) == ([], 0)
