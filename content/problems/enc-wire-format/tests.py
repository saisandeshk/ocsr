import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
varint, zigzag, unzigzag = mod.varint, mod.zigzag, mod.unzigzag
encode, decode = mod.encode, mod.decode


def test_varints_from_the_official_description():
    assert varint(1) == b"\x01" and varint(150) == b"\x96\x01"
    assert (
        varint(0) == b"\x00" and varint(127) == b"\x7f" and varint(128) == b"\x80\x01"
    )
    assert varint(2**64 - 1) == b"\xff" * 9 + b"\x01"


def test_messages_from_the_official_description():
    assert encode([(1, 150)]) == bytes.fromhex("089601")
    assert encode([(2, b"testing")]) == bytes.fromhex("120774657374696e67")
    # A message in a message is a field with bytes.
    assert encode([(3, encode([(1, 150)]))]) == bytes.fromhex("1a03089601")


def test_the_sign_goes_into_the_lowest_bit():
    pairs = {0: 0, -1: 1, 1: 2, -2: 3, 2**31 - 1: 2**32 - 2, -(2**31): 2**32 - 1}
    pairs |= {2**63 - 1: 2**64 - 2, -(2**63): 2**64 - 1}
    assert {n: zigzag(n) for n in pairs} == pairs
    assert all(unzigzag(z) == n for n, z in pairs.items())


def test_large_field_numbers_have_a_longer_key():
    assert len(encode([(15, 0)])) == 2 and len(encode([(16, 0)])) == 3
    top = 2**29 - 1
    assert decode(encode([(top, 5), (top, b"")])) == [(top, 5), (top, b"")]


def test_order_and_repetition_are_kept():
    fields = [(4, 1), (1, b"x"), (4, 0), (4, 3), (1, b"")]
    assert decode(encode(fields)) == fields and decode(b"") == []


def test_kinds_that_are_skipped():
    data = (
        varint(7 << 3 | 1)
        + b"12345678"
        + encode([(1, 9)])
        + varint(8 << 3 | 5)
        + b"1234"
    )
    assert decode(data) == [(1, 9)]
    assert decode(varint(8 << 3 | 5) + b"\xff" * 4 + encode([(2, b"z")])) == [(2, b"z")]


def test_data_that_ends_too_early():
    whole = encode([(1, 300), (2, b"hello"), (500, 2**40)])
    good = {0, 3, 10, len(whole)}
    for n in range(len(whole) + 1):
        if n in good:
            assert (
                decode(whole[:n])
                == [(1, 300), (2, b"hello"), (500, 2**40)][: sorted(good).index(n)]
            )
        else:
            with pytest.raises(ValueError):
                decode(whole[:n])
    for tail in (varint(1 << 3 | 1) + b"1234567", varint(1 << 3 | 5) + b"123"):
        with pytest.raises(ValueError):
            decode(tail)


def test_data_that_makes_no_sense():
    for bad in (b"\x0b", b"\x0c", b"\x0e", b"\x0f", b"\x08" + b"\xff" * 10 + b"\x01"):
        with pytest.raises(ValueError):
            decode(bad)
    with pytest.raises(ValueError):
        decode(varint(1 << 3 | 2) + varint(2**60) + b"abc")


def test_random_messages_come_back():
    rng = random.Random(1)
    for _ in range(300):
        fields = []
        for _ in range(rng.randrange(6)):
            value = rng.getrandbits(rng.randrange(1, 65))
            fields.append(
                (
                    rng.randint(1, 3000),
                    rng.choice([value, rng.randbytes(rng.randrange(300))]),
                )
            )
        assert decode(encode(fields)) == fields
