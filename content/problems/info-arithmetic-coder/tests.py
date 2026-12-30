import math
import random
import time
from fractions import Fraction

import pytest

from _load import load_solution

mod = load_solution(__file__)
interval, encode, decode = mod.interval, mod.encode, mod.decode


def always(*weights):
    return lambda past: list(weights)


def moody(past):
    """The weights depend on the last two symbols, and one symbol is impossible."""
    a, b = [0, 0, *past][-2:]
    weights = [1 + 5 * a, 3, 2 + b, 7]
    weights[(a + b) % 4] = 0
    return weights


def draw(rng, model, count):
    past = []
    for _ in range(count):
        weights = model(past)
        past.append(rng.choices(range(len(weights)), weights)[0])
    return past


def surprise(symbols, model):
    """The sum of the logarithms, one symbol at a time."""
    past, bits = [], 0.0
    for symbol in symbols:
        weights = model(past)
        bits += math.log2(sum(weights) / weights[symbol])
        past.append(symbol)
    return bits


def number(bits):
    return Fraction(int("".join(map(str, bits)), 2), 2 ** len(bits))


def test_the_interval_of_three_symbols_by_hand():
    low, width = interval([0, 2, 1], always(2, 1, 1))
    assert (low, width) == (Fraction(7, 16), Fraction(1, 32))
    assert interval([], always(2, 1, 1)) == (0, 1)
    assert interval([1, 0], always(2, 0, 1))[1] == 0


def test_the_intervals_of_all_messages_lie_side_by_side():
    at = 0
    for a in range(4):
        for b in range(4):
            for c in range(4):
                low, width = interval([a, b, c], moody)
                assert low == at or width == 0
                at += width
    assert at == 1


def test_the_bits_lie_in_the_interval_whatever_follows():
    rng = random.Random(0)
    model = always(4, 1, 2, 1)
    for count in range(40):
        symbols = draw(rng, model, count)
        low, width = interval(symbols, model)
        bits = encode(symbols, model)
        assert all(bit in (0, 1) for bit in bits)
        first = number(bits)
        assert low <= first and first + Fraction(1, 2 ** len(bits)) <= low + width


def test_a_message_comes_back_and_is_short():
    rng = random.Random(1)
    for count in (0, 1, 2, 3, 10, 100, 1000):
        for model in (moody, always(1, 1, 1), always(5), always(1, 2**32 - 1)):
            symbols = draw(rng, model, count)
            kept = list(symbols)
            bits = encode(symbols, model)
            assert symbols == kept
            assert decode(bits, count, model) == symbols
            assert len(bits) <= surprise(symbols, model) + 2.001


def test_ten_thousand_likely_symbols_need_a_handful_of_bits():
    model = always(9999, 1)
    bits = encode([0] * 10_000, model)
    assert len(bits) <= 3
    assert decode(bits, 10_000, model) == [0] * 10_000


def test_the_interval_can_stay_around_the_middle():
    model = always(1, 1, 1)
    for tail in ([0], [2], []):
        symbols = [1] * 700 + tail
        bits = encode(symbols, model)
        assert len(bits) <= len(symbols) * math.log2(3) + 2.001
        assert decode(bits, len(symbols), model) == symbols


def test_what_stands_behind_the_message_does_not_matter():
    rng = random.Random(2)
    for _ in range(50):
        symbols = draw(rng, moody, 30)
        bits = encode(symbols, moody)
        for more in ([0] * 90, [1] * 90, [rng.randrange(2) for _ in range(90)]):
            assert decode(bits + more, 30, moody) == symbols


def test_an_impossible_symbol_is_refused():
    with pytest.raises(ValueError):
        encode([0, 2, 1], always(3, 0, 1))
    assert decode(encode([0, 2], always(3, 0, 1)), 2, always(3, 0, 1)) == [0, 2]


def test_a_model_that_learns_agrees_on_both_sides():
    rng = random.Random(3)
    symbols = [0]
    for _ in range(3000):
        symbols.append(symbols[-1] if rng.random() < 0.95 else rng.randrange(3))
    size = {}
    for k in (0, 1):
        bits = encode(symbols, mod.counting(k, 3))
        assert decode(bits, len(symbols), mod.counting(k, 3)) == symbols
        size[k] = len(bits)
        assert size[k] <= surprise(symbols, mod.counting(k, 3)) + 2.001
    assert size[1] < 0.3 * size[0]


def test_the_time_grows_only_with_the_length():
    rng = random.Random(4)
    symbols = rng.choices(range(3), (6, 3, 1), k=60_000)
    model = always(6, 3, 1)
    start = time.thread_time()
    bits = encode(symbols, model)
    assert decode(bits, len(symbols), model) == symbols
    assert time.thread_time() - start < 5
