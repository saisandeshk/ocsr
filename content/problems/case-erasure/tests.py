import random
import time
from itertools import combinations

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
encode, decode, loss, times = mod.encode, mod.decode, mod.loss, mod.times


def test_the_first_pieces_are_the_data_itself():
    pieces = encode(b"abcdefgh", 4, 6)
    assert pieces[:4] == [b"ab", b"cd", b"ef", b"gh"] and len(pieces) == 6
    assert all(type(p) is bytes and len(p) == 2 for p in pieces)
    assert encode(b"abcde", 3, 3) == [b"ab", b"cd", b"e\0"]


def test_with_one_data_piece_all_are_copies():
    assert encode(b"xyz", 1, 4) == [b"xyz"] * 4


def test_the_additional_pieces_lie_on_the_same_polynomial():
    # Two data pieces: a straight line through the values at 0 and 1.
    a, b, c, d = encode(bytes([7, 200]), 2, 4)
    slope = a[0] ^ b[0]
    assert c[0] == times(slope, 2) ^ a[0] and d[0] == times(slope, 3) ^ a[0]


def test_any_k_pieces_are_enough():
    data = bytes(range(60, 80))
    pieces = encode(data, 4, 7)
    for chosen in combinations(range(7), 4):
        assert decode({i: pieces[i] for i in chosen}, 4, 20) == data
    assert decode(dict(enumerate(pieces)), 4, 20) == data


def test_fewer_pieces_are_refused():
    pieces = encode(b"abcdef", 3, 5)
    with pytest.raises(ValueError):
        decode({0: pieces[0], 4: pieces[4]}, 3, 6)


def test_the_length_decides_what_was_added():
    for data in (b"", b"x", b"ends with zeros\0\0", bytes(13)):
        pieces = encode(data, 5, 8)
        assert decode({i: pieces[i] for i in (7, 2, 5, 6, 0)}, 5, len(data)) == data
    assert encode(b"", 5, 8) == [b""] * 8


def test_random_shapes_and_losses():
    rng = random.Random(1)
    for _ in range(40):
        n = rng.randint(1, 20)
        k = rng.randint(1, n)
        data = rng.randbytes(rng.randint(1, 200))
        pieces = encode(data, k, n)
        chosen = rng.sample(range(n), k)
        assert decode({i: pieces[i] for i in chosen}, k, len(data)) == data


def test_the_largest_number_of_pieces():
    data = random.Random(2).randbytes(90)
    pieces = encode(data, 3, 256)
    assert decode({i: pieces[i] for i in (255, 128, 254)}, 3, 90) == data


def test_the_probability_of_a_loss():
    assert loss(3, 1, 0.1) == pytest.approx(0.001)
    assert loss(5, 5, 0.1) == pytest.approx(1 - 0.9**5)
    total = 0.0
    for lost in range(7):
        for _ in combinations(range(6), lost):
            total += 0.2**lost * 0.8 ** (6 - lost) if lost > 2 else 0
    assert loss(6, 4, 0.2) == pytest.approx(total)


def test_large_pieces_are_no_problem():
    data = np.random.default_rng(3).bytes(2_000_000)
    began = time.thread_time()
    pieces = encode(data, 8, 12)
    assert decode({i: pieces[i] for i in range(4, 12)}, 8, len(data)) == data
    assert time.thread_time() - began < 1.5
