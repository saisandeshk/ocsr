import hashlib

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
play, advantage, remember = mod.play, mod.advantage, mod.remember


def clear(key, message, rng):
    """No cipher at all."""
    return message


def fresh(bits):
    """A pad from the key and a random number of so many bits."""

    def scheme(key, message, rng):
        nonce = int(rng.integers(2**bits))
        pad = hashlib.sha256(key + nonce.to_bytes(8, "big")).digest()
        return nonce, bytes(m ^ p for m, p in zip(message, pad))

    return scheme


def read(ask, challenge):
    return 0 if challenge(b"a", b"b") == b"a" else 1


def test_without_a_cipher_every_game_is_won():
    rng = np.random.default_rng(0)
    assert all(play(clear, read, rng) is True for _ in range(30))


def test_who_says_the_opposite_is_always_wrong():
    rng = np.random.default_rng(1)
    wrong = lambda ask, challenge: 1 - read(ask, challenge)
    assert not any(play(clear, wrong, rng) for _ in range(30))
    # And has the same advantage, because one can turn the answer around.
    assert advantage(clear, wrong, 30, rng) == 1.0


def test_a_fixed_answer_wins_half_of_the_games():
    rng = np.random.default_rng(2)
    won = sum(play(clear, lambda ask, challenge: 0, rng) for _ in range(2000))
    assert 0.45 < won / 2000 < 0.55
    assert advantage(clear, lambda ask, challenge: 1, 2000, rng) < 0.1


def test_the_scheme_gets_key_message_and_generator():
    rng, seen = np.random.default_rng(3), []

    def scheme(key, message, r):
        seen.append((key, message, r))
        return message

    def adversary(ask, challenge):
        assert ask(b"first") == b"first" and ask(b"other") == b"other"
        challenge(b"left", b"left")
        assert ask(b"after") == b"after"
        return 0

    play(scheme, adversary, rng)
    assert [m for _, m, _ in seen] == [b"first", b"other", b"left", b"after"]
    assert len({k for k, _, _ in seen}) == 1 and len(seen[0][0]) == 16
    assert all(r is rng for _, _, r in seen)


def test_every_game_has_a_key_of_its_own():
    rng, keys = np.random.default_rng(4), set()
    advantage(
        lambda k, m, r: keys.add(k), lambda ask, ch: int(ask(b"x") is None), 50, rng
    )
    assert len(keys) == 50


def test_a_second_challenge_is_refused():
    def greedy(ask, challenge):
        challenge(b"a", b"b")
        with pytest.raises(ValueError):
            challenge(b"a", b"b")
        return 0

    play(clear, greedy, np.random.default_rng(5))


def test_two_messages_of_different_lengths_are_refused():
    def sly(ask, challenge):
        with pytest.raises(ValueError):
            challenge(b"yes", b"no")
        return 0

    play(clear, sly, np.random.default_rng(6))


def test_a_scheme_without_randomness_loses_after_one_question():
    rng = np.random.default_rng(7)
    assert advantage(fresh(0), remember(1), 200, rng) == 1.0


def test_the_adversary_asks_as_often_as_it_was_told():
    rng, count = np.random.default_rng(8), []
    play(lambda k, m, r: count.append(m) or len(count), remember(12), rng)
    assert len(count) == 13 and len(set(count[:12])) == 1


def test_the_advantage_is_the_chance_that_a_nonce_returns():
    rng = np.random.default_rng(9)
    for bits, asks in ((4, 4), (6, 40)):
        want = 1 - (1 - 2**-bits) ** asks
        assert abs(advantage(fresh(bits), remember(asks), 2500, rng) - want) < 0.08


def test_a_long_nonce_leaves_a_coin():
    rng = np.random.default_rng(10)
    assert advantage(fresh(40), remember(16), 2000, rng) < 0.1
