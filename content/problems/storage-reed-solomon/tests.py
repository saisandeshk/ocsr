import time
from itertools import combinations

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
multiply, encode, rebuild, correct = mod.multiply, mod.encode, mod.rebuild, mod.correct


def product(a, b):
    """Multiplies as polynomials first, and divides by 0x11D at the end."""
    whole = 0
    for i in range(8):
        if b >> i & 1:
            whole ^= a << i
    for i in range(7, -1, -1):
        if whole >> (i + 8) & 1:
            whole ^= 0x11D << i
    return whole


def random_bytes(shape, seed):
    return np.random.default_rng(seed).integers(0, 256, shape, dtype=np.uint8)


def test_products_of_small_and_large_bytes():
    assert multiply(3, 7) == 9 and multiply(0, 200) == 0 and multiply(1, 200) == 200
    assert multiply(2, 0x80) == 0x1D and multiply(0x80, 2) == 0x1D
    rng = np.random.default_rng(0)
    for a, b in rng.integers(0, 256, (300, 2)).tolist():
        assert multiply(a, b) == multiply(b, a) == product(a, b)


def test_every_byte_but_zero_has_an_inverse():
    assert all(sum(multiply(a, b) == 1 for b in range(256)) == 1 for a in range(1, 256, 7))


def test_two_pieces_lie_on_a_line():
    data = np.array([[10, 0], [11, 255]], dtype=np.uint8)
    pieces = encode(data, 2)
    assert pieces.dtype == np.uint8 and pieces.shape == (4, 2)
    assert (pieces[:2] == data).all()
    for x in (2, 3):
        right = [multiply(x, 10 ^ 11) ^ 10, multiply(x, 255)]
        assert pieces[x].tolist() == right


def test_one_piece_is_copied():
    data = random_bytes((1, 5), 1)
    assert (encode(data, 3) == data).all()
    assert (rebuild({3: data[0]}, 1) == data).all()


def test_any_choice_of_pieces_gives_the_data_back():
    data = random_bytes((4, 9), 2)
    pieces = encode(data, 3)
    before = pieces.copy()
    for left in combinations(range(7), 4):
        got = rebuild({i: pieces[i] for i in reversed(left)}, 4)
        assert got.dtype == np.uint8 and (got == data).all()
    assert (rebuild(dict(enumerate(pieces)), 4) == data).all()
    assert (pieces == before).all()


def test_all_256_places_can_be_used():
    data = random_bytes((3, 2), 3)
    pieces = encode(data, 253)
    assert (rebuild({i: pieces[i] for i in (255, 128, 77)}, 3) == data).all()


def test_large_pieces_take_a_moment():
    data = random_bytes((10, 1_000_000), 4)
    multiply(1, 1), encode(data[:, :1], 1)
    begin = time.thread_time()
    pieces = encode(data, 4)
    got = rebuild({i: pieces[i] for i in range(4, 14)}, 10)
    assert time.thread_time() - begin < 5
    assert (got == data).all()


def test_wrong_bytes_are_found_and_corrected():
    rng = np.random.default_rng(5)
    for k, n in ((1, 3), (4, 8), (5, 12), (6, 11), (20, 30), (40, 64)):
        right = encode(random_bytes((k, 1), n), n - k)[:, 0]
        for wrong in range((n - k) // 2 + 1):
            word = right.copy()
            word[rng.choice(n, wrong, replace=False)] ^= rng.integers(1, 256, wrong, dtype=np.uint8)
            before = word.copy()
            got = correct(word, k)
            assert got.dtype == np.uint8 and got.tolist() == right.tolist()
            assert (word == before).all()


def test_mistakes_at_the_first_places_count_too():
    right = encode(random_bytes((6, 1), 6), 6)[:, 0]
    for places in ((0,), (0, 1), (0, 1, 2), (9, 10, 11), (0, 6, 11)):
        word = right.copy()
        word[list(places)] = 0
        assert correct(word, 6).tolist() == right.tolist()


def test_a_word_without_room_for_mistakes_stays():
    right = encode(random_bytes((5, 1), 7), 1)[:, 0]
    assert correct(right, 5).tolist() == right.tolist()
