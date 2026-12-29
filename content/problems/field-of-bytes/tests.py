import random
import time

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
times, factor, reciprocal = mod.times, mod.factor, mod.reciprocal

AES = 0b100011011


def coefficients(a):
    return [int(bit) for bit in bin(a)[2:]]


def number(bits):
    return int("".join(str(int(b)) for b in bits) or "0", 2)


def product_of(a, b):
    """With whole numbers as coefficients, and modulo 2 only at the end."""
    return number(np.convolve(coefficients(a), coefficients(b)) % 2)


def remainder(a, m):
    """Long division with lists of coefficients."""
    top, below = coefficients(a), coefficients(m)
    while len(top) >= len(below):
        if top[0]:
            top = [(x + y) % 2 for x, y in zip(top, below + [0] * len(top))]
        top = top[1:]
    return number(top)


def test_products_against_long_multiplication():
    rng = random.Random(0)
    for _ in range(300):
        d = rng.randint(1, 16)
        m = 2**d + rng.randrange(2**d)
        a, b = rng.randrange(2**d), rng.randrange(2**d)
        assert times(a, b, m) == remainder(product_of(a, b), m), (a, b, m)


def test_the_example_of_the_standard():
    assert times(0x57, 0x83, AES) == 0xC1 and times(0x57, 0x13, AES) == 0xFE
    assert reciprocal(0x53, AES) == 0xCA


def test_the_factors_of_products():
    rng = random.Random(1)
    for _ in range(60):
        m = product_of(rng.randrange(2, 256), rng.randrange(2, 256))
        f = factor(m)
        assert f is not None and 1 < f and len(bin(f)) < len(bin(m))
        assert remainder(m, f) == 0


def test_all_irreducible_polynomials_up_to_degree_eight():
    products = {product_of(a, b) for a in range(2, 128) for b in range(2, 128)}
    products |= {product_of(a, b) for a in (2, 3) for b in range(128, 256)}
    counts = []
    for d in range(1, 9):
        found = [m for m in range(2**d, 2 ** (d + 1)) if factor(m) is None]
        assert not products & set(found)
        counts.append(len(found))
    assert counts == [2, 1, 2, 3, 6, 9, 18, 30]


def test_every_byte_has_a_reciprocal():
    others = [reciprocal(a, AES) for a in range(1, 256)]
    assert sorted(others) == list(range(1, 256))
    assert all(
        remainder(product_of(a, b), AES) == 1 for a, b in enumerate(others, start=1)
    )


def test_small_fields_have_reciprocals():
    assert [reciprocal(a, 0b111) for a in (1, 2, 3)] == [1, 3, 2]
    assert reciprocal(1, 0b10) == reciprocal(1, 0b11) == 1


def test_a_thousand_reciprocals_in_a_large_field():
    m = 0b10001000000001011
    assert factor(m) is None
    rng = random.Random(2)
    numbers = [rng.randrange(1, 2**16) for _ in range(1000)]
    start = time.thread_time()
    others = [reciprocal(a, m) for a in numbers]
    assert time.thread_time() - start < 1
    assert all(
        remainder(product_of(a, b), m) == 1 for a, b in zip(numbers[:50], others)
    )
