import numpy as np

from _load import load_solution

_module = load_solution(__file__)
encode, decode = _module.encode, _module.decode

# A quarter turn to the left, and three words that point right, up and down.
TURN = np.array([[0.0, -1.0], [1.0, 0.0]])
THREE = np.array([[1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])


def world(V, D, seed=0):
    rng = np.random.default_rng(seed)
    E = rng.normal(size=(V, D))
    return (
        E / np.linalg.norm(E, axis=1, keepdims=True),
        np.linalg.qr(rng.normal(size=(D, D)))[0],
        rng,
    )


def test_two_words_by_hand():
    # Right, turned to the left, is up. Then down is added, and they cancel.
    assert np.allclose(encode(np.array([0]), THREE, TURN), [1, 0])
    assert np.allclose(encode(np.array([0, 2]), THREE, TURN), [0, 0])
    assert np.allclose(encode(np.array([2, 0]), THREE, TURN), [2, 0])


def test_an_empty_sentence_leaves_an_empty_memory():
    h = encode(np.array([], dtype=int), THREE, TURN)
    assert h.shape == (2,) and not h.any() and decode(h, 0, THREE, TURN) == []


def test_the_memory_is_a_sum_of_turned_vectors():
    E, R, rng = world(50, 6)
    words = rng.integers(50, size=5)
    want = sum(np.linalg.matrix_power(R, 4 - i) @ E[w] for i, w in enumerate(words))
    assert np.allclose(encode(words, E, R), want)


def test_a_short_sentence_comes_back_in_order():
    E, R, rng = world(1000, 512)
    for S in (1, 2, 7):
        words = rng.integers(1000, size=S).tolist()
        got = decode(encode(np.array(words), E, R), S, E, R)
        assert got == words and all(type(w) is int for w in got)


def test_the_same_word_twice_is_read_twice():
    E, R, _ = world(100, 400, seed=1)
    assert decode(encode(np.array([5, 5, 9, 5]), E, R), 4, E, R) == [5, 5, 9, 5]


def test_each_found_word_is_taken_out():
    # Without a rotation, the words lie on top of each other.
    # Read out: 1 of (1, 4), then 1 of (1, 3), then 1 of (1, 2).
    # Now both are equal, and 0 goes first.
    assert decode(np.array([1.0, 4.0, 0.0]), 5, np.eye(3), np.eye(3)) == [1, 0, 1, 1, 1]


def test_of_equal_words_the_smaller_number_wins():
    E = np.array([[0.0, 1.0], [1.0, 0.0], [1.0, 0.0]])
    assert decode(np.array([1.0, 0.0]), 1, E, TURN) == [1]


def test_a_memory_of_fixed_size_holds_only_so_many_words():
    E, R, rng = world(1000, 256, seed=2)
    share = {}
    for S in (8, 48):
        hits = [
            np.mean(np.array(decode(encode(w, E, R), S, E, R)) == w)
            for w in rng.integers(1000, size=(10, S))
        ]
        share[S] = np.mean(hits)
    assert share[8] > 0.95 and share[48] < 0.3


def test_what_is_passed_in_stays():
    E, R, rng = world(20, 8)
    words, h = rng.integers(20, size=4), rng.normal(size=8)
    before = [a.copy() for a in (words, h, E, R)]
    encode(words, E, R)
    decode(h, 3, E, R)
    assert all(np.array_equal(a, b) for a, b in zip(before, (words, h, E, R)))
