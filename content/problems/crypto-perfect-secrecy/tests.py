from fractions import Fraction
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
ciphertexts, leak = mod.ciphertexts, mod.leak


def xor(key, message):
    return key ^ message


def shift(key, message):
    return tuple((m + key[i % len(key)]) % 5 for i, m in enumerate(message))


def test_each_key_counts_with_the_same_chance():
    quarter = Fraction(1, 4)
    assert ciphertexts(xor, [0, 1, 2, 3], 2) == dict.fromkeys(range(4), quarter)


def test_a_key_that_stands_there_twice_is_drawn_twice_as_often():
    got = ciphertexts(xor, [0, 1, 1, 3], 0)
    assert got == {0: Fraction(1, 4), 1: Fraction(1, 2), 3: Fraction(1, 4)}


def test_two_keys_may_lead_to_the_same_text():
    got = ciphertexts(lambda k, m: (k * m) % 6, [1, 2, 3, 4, 5], 3)
    assert got == {3: Fraction(3, 5), 0: Fraction(2, 5)}


def test_the_results_are_exact_fractions():
    got = ciphertexts(xor, [0, 1, 2], 0)
    assert all(isinstance(p, Fraction) for p in got.values()) and sum(got.values()) == 1
    assert isinstance(leak(xor, [0, 1, 2], [0, 1]), Fraction)


def test_a_key_as_long_as_the_message_leaks_nothing():
    keys = list(product(range(5), repeat=2))
    assert leak(shift, keys, list(product(range(5), repeat=2))) == 0


def test_a_key_that_is_used_twice_tells_two_messages_apart():
    keys = [(k,) for k in range(5)]
    assert leak(shift, keys, [(0, 0), (0, 1)]) == 1
    # These two have the same difference between their numbers.
    assert leak(shift, keys, [(0, 1), (3, 4)]) == 0


def test_the_worst_pair_of_messages_decides():
    # The first two look the same, and the third looks like neither.
    keys = [(k,) for k in range(5)]
    assert leak(shift, keys, [(0, 1), (3, 4), (2, 2)]) == 1


def test_a_missing_key_leaks_its_share():
    # Of 8 keys, 0 is missing: no message is ever sent as it is.
    assert leak(xor, list(range(1, 8)), [0, 5, 6]) == Fraction(1, 7)


def test_a_remainder_that_does_not_fit_leaks():
    # 16 values modulo 5: the 0 comes 4 times, the others 3 times.
    keys = [(v % 5,) for v in range(16)]
    assert leak(shift, keys, [(0,), (1,)]) == Fraction(1, 16)


def test_the_leak_is_what_the_best_guess_gains():
    keys = [0, 1, 1, 2, 5, 7, 7, 7]
    for a, b in ((0, 1), (2, 7), (3, 4)):
        pa, pb = ciphertexts(xor, keys, a), ciphertexts(xor, keys, b)
        right = sum(max(pa.get(c, 0), pb.get(c, 0)) for c in range(8)) / 2
        assert leak(xor, keys, [a, b]) == 2 * right - 1


def test_a_single_message_has_nothing_to_compare():
    assert leak(xor, [0, 1], [1]) == 0 and leak(xor, [0, 1], []) == 0
