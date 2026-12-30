import time
from itertools import product

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
channel_beliefs, from_checks, decode = mod.channel_beliefs, mod.from_checks, mod.decode


def random_checks(n, rng):
    return np.concatenate([rng.permutation(n).reshape(-1, 6) for _ in range(3)])


def a_word(checks, n, rng):
    """One word that fulfills the checks, drawn at random:
    elimination on rows of bits."""
    pivots = {}
    for check in checks:
        row = sum(1 << int(i) for i in check)
        for place, other in pivots.items():
            if row >> place & 1:
                row ^= other
        if row:
            new = row.bit_length() - 1
            for place in pivots:
                if pivots[place] >> new & 1:
                    pivots[place] ^= row
            pivots[new] = row
    word = rng.integers(0, 2, n)
    word[list(pivots)] = 0
    values = {
        p: sum(int(word[i]) for i in range(n) if r >> i & 1) % 2
        for p, r in pivots.items()
    }
    for place, value in values.items():
        word[place] = value
    assert word.any() and not (word[checks].sum(axis=1) % 2).any()
    return word


def test_a_belief_is_positive_for_a_zero():
    got = channel_beliefs(np.array([0, 1, 1]), 0.1)
    np.testing.assert_allclose(got, np.log(9) * np.array([1, -1, -1]))
    np.testing.assert_allclose(channel_beliefs(np.array([1, 0]), 0.5), 0, atol=1e-12)


def test_checks_of_three_bits_by_hand():
    a, b = np.log(3), np.log(5 / 3)
    got = from_checks(np.array([[a, a, 0.0], [a, -a, a]]))
    np.testing.assert_allclose(got, [[0, 0, b], [-b, b, -b]], atol=1e-12)


def test_what_a_check_says_agrees_with_all_cases():
    messages = np.random.default_rng(0).normal(size=(3, 5)) * 2
    got = from_checks(messages)
    assert got.shape == (3, 5)
    one = 1 / (1 + np.exp(messages))
    for c, j in np.ndindex(3, 5):
        chance = [0.0, 0.0]
        others = np.delete(one[c], j)
        for bits in product((0, 1), repeat=4):
            chance[sum(bits) % 2] += np.where(bits, others, 1 - others).prod()
        np.testing.assert_allclose(got[c, j], np.log(chance[0] / chance[1]))


def test_beliefs_of_a_thousand_and_of_zero():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        got = from_checks(np.array([[1000, -1000.5, 3000, 2000], [0, 50, 0, 900.0]]))
    lost = np.log1p(np.exp(-0.5))
    right = [[-1000.5, 1000, -1000 + lost, -1000 + lost], [0, 0, 0, 0]]
    np.testing.assert_allclose(got, right, atol=1e-9)


def test_a_word_that_fulfills_the_checks_needs_no_round():
    checks = np.array([[0, 1, 2], [2, 3, 4]])
    beliefs = np.array([-1.0, -2.0, 3.0, -0.5, -4.0])
    word, total, done = decode(checks, beliefs, 10)
    assert list(word) == [1, 1, 0, 1, 1] and done == 0
    np.testing.assert_array_equal(total, beliefs)
    word, _, done = decode(checks, np.array([0.0, 1.0, 2.0, 1.0, 0.5]), 10)
    assert list(word) == [0, 0, 0, 0, 0] and done == 0


def test_the_first_round_by_hand():
    checks = np.array([[0, 1, 2], [2, 3, 4], [4, 5, 0]])
    a, b = np.log(9), np.log(0.82 / 0.18)
    word, total, done = decode(checks, np.array([a, a, -a, a, a, a]), 10)
    assert not word.any() and done == 1
    np.testing.assert_allclose(total, [a, a - b, 2 * b - a, a - b, a, a + b])


def test_without_circles_the_beliefs_are_exact():
    checks = np.array([[0, 1, 2], [2, 3, 4], [4, 5, 6], [2, 7, 8]])
    beliefs = -np.array([0.3, 0.1, 0.2, 0.4, 0.15, 0.25, 0.35, 0.05, 0.12])
    word, total, done = decode(checks, beliefs, 12)
    assert done == 12
    words = np.array(list(product((0, 1), repeat=9)))
    words = words[(words[:, checks].sum(axis=2) % 2 == 0).all(axis=1)]
    chance = np.exp(-words @ beliefs)
    one = chance @ words
    np.testing.assert_allclose(total, np.log((chance.sum() - one) / one), atol=1e-10)
    np.testing.assert_array_equal(word, total < 0)


def test_lost_bits_have_the_belief_zero_and_come_back():
    rng = np.random.default_rng(1)
    checks = random_checks(600, rng)
    sent = a_word(checks, 600, rng)
    beliefs = 1000 * (1 - 2.0 * sent)
    beliefs[rng.permutation(600)[:200]] = 0
    word, _, done = decode(checks, beliefs, 100)
    np.testing.assert_array_equal(word, sent)
    assert 0 < done < 100


def test_flipped_bits_in_any_word_are_repaired():
    rng = np.random.default_rng(2)
    checks = random_checks(1200, rng)
    sent = a_word(checks, 1200, rng)
    beliefs = channel_beliefs(sent ^ (rng.random(1200) < 0.05), 0.05)
    before = checks.copy(), beliefs.copy()
    word, total, _ = decode(checks, beliefs, 50)
    np.testing.assert_array_equal(word, sent)
    assert (np.sign(total) == 1 - 2 * sent).all()
    assert (checks == before[0]).all() and (beliefs == before[1]).all()


def test_the_rounds_end_when_there_is_too_much_noise():
    rng = np.random.default_rng(3)
    checks = random_checks(1200, rng)
    received = (rng.random(1200) < 0.15).astype(int)
    word, total, done = decode(checks, channel_beliefs(received, 0.15), 7)
    assert done == 7 and (word[checks].sum(axis=1) % 2).any()
    np.testing.assert_array_equal(word, total < 0)


def test_twelve_thousand_bits_with_seven_percent_wrong():
    rng = np.random.default_rng(4)
    checks = random_checks(12_000, rng)
    received = (rng.random(12_000) < 0.07).astype(int)
    start = time.thread_time()
    word, _, done = decode(checks, channel_beliefs(received, 0.07), 100)
    assert time.thread_time() - start < 3
    assert received.sum() > 700 and not word.any() and done < 30
