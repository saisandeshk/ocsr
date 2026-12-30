import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
multiply, solve, correct, encode = mod.multiply, mod.solve, mod.correct, mod.encode


def product(a, b):
    """Multiplies the polynomials first, and divides by 0x11D at the end."""
    whole = 0
    for i in range(8):
        if b >> i & 1:
            whole ^= a << i
    for i in range(7, -1, -1):
        if whole >> (i + 8) & 1:
            whole ^= 0x11D << i
    return whole


def times(A, x):
    result = []
    for row in A:
        total = 0
        for a, v in zip(row, x):
            total ^= product(a, v)
        result.append(total)
    return result


def damaged(word, places, rng):
    word = bytearray(word)
    for place in places:
        word[place] ^= rng.randint(1, 255)
    return bytes(word)


def test_products_of_small_and_large_bytes():
    assert multiply(3, 7) == 9 and multiply(0, 200) == 0 and multiply(1, 200) == 200
    assert multiply(2, 0x80) == 0x1D and multiply(0x80, 2) == 0x1D
    rng = random.Random(0)
    for _ in range(300):
        a, b = rng.randrange(256), rng.randrange(256)
        assert multiply(a, b) == multiply(b, a) == product(a, b)


def test_every_byte_but_zero_has_an_inverse():
    assert all(
        sum(multiply(a, b) == 1 for b in range(256)) == 1 for a in range(1, 256, 7)
    )


def test_equations_with_one_solution():
    assert solve([[1, 1], [0, 1]], [5, 3]) == [6, 3]
    assert solve([[0, 2], [1, 0]], [2, 9]) == [9, 1]
    rng = random.Random(1)
    for n in (1, 3, 8):
        A = [[rng.randrange(256) for _ in range(n)] for _ in range(n)]
        x = [rng.randrange(256) for _ in range(n)]
        before = [list(row) for row in A]
        assert times(A, solve(A, times(A, x))) == times(A, x)
        assert A == before


def test_an_equation_can_be_solved_for_every_byte_but_zero():
    for a in range(1, 256):
        assert product(a, solve([[a]], [1])[0]) == 1


def test_equations_with_many_solutions_or_none():
    assert solve([[1, 1], [2, 2]], [5, 5]) is None
    assert solve([[0]], [0]) == [0] and solve([[0]], [1]) is None
    A = [[0, 1, 3], [0, 2, 6], [0, 7, 7], [0, 6, 4]]
    b = times(A, [4, 5, 6])
    assert times(A, solve(A, b)) == b
    assert solve(A, [*b[:3], b[3] ^ 1]) is None
    assert times([[1, 2, 3]], solve([[1, 2, 3]], [77])) == [77]


def test_a_word_without_mistakes_stays_as_it_is():
    for text, extra in ((b"a", 0), (b"a", 4), (b"abc", 1), (b"hello world", 6)):
        assert correct(encode(text, extra), len(text)) == text


def test_every_number_of_mistakes_up_to_the_limit():
    rng = random.Random(2)
    for k, n in ((1, 3), (4, 8), (5, 12), (6, 11), (20, 30), (24, 40)):
        text = rng.randbytes(k)
        word = encode(text, n - k)
        for wrong in range((n - k) // 2 + 1):
            assert correct(damaged(word, rng.sample(range(n), wrong), rng), k) == text


def test_mistakes_at_the_ends_of_the_word_count_too():
    rng = random.Random(3)
    word = encode(b"sesame", 6)
    for places in ((0,), (0, 1), (0, 1, 2), (9, 10, 11), (5, 6, 7), (0, 6, 11)):
        assert correct(damaged(word, places, rng), 6) == b"sesame"
        blank = bytes(0 if i in places else b for i, b in enumerate(word))
        assert correct(blank, 6) == b"sesame"


def test_too_many_mistakes_are_reported():
    rng, reported = random.Random(4), 0
    for _ in range(20):
        word = encode(b"meet me", 8)
        try:
            text = correct(damaged(word, rng.sample(range(15), 6), rng), 7)
        except ValueError:
            reported += 1
        else:
            assert text != b"meet me"
    assert reported > 15
    with pytest.raises(ValueError):
        correct(bytes([1, 2, 4]), 2)
