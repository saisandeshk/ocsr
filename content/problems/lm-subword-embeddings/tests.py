import numpy as np

from _load import load_solution

_module = load_solution(__file__)
char_ngrams, subword_embedding = _module.char_ngrams, _module.subword_embedding


def test_pieces_of_three_and_the_whole_word():
    assert char_ngrams("where", 3, 3) == ["<wh", "whe", "her", "ere", "re>", "<where>"]


def test_short_pieces_come_first():
    assert char_ngrams("cat", 2, 3) == [
        "<c",
        "ca",
        "at",
        "t>",
        "<ca",
        "cat",
        "at>",
        "<cat>",
    ]


def test_the_whole_word_is_there_only_once():
    assert char_ngrams("ab", 2, 4) == ["<a", "ab", "b>", "<ab", "ab>", "<ab>"]
    assert char_ngrams("a", 3, 3) == ["<a>"]


def test_a_word_shorter_than_its_pieces():
    assert char_ngrams("hi", 5, 6) == ["<hi>"]


def test_a_piece_that_appears_twice_stays_twice():
    assert char_ngrams("banana", 3, 3) == [
        "<ba",
        "ban",
        "ana",
        "nan",
        "ana",
        "na>",
        "<banana>",
    ]


def test_the_vector_is_the_mean_of_the_known_pieces():
    # "ca" and "at" are known, "<c", "t>" and "<cat>" are not: the sum is divided by 2.
    table = {
        "ca": np.array([1.0, 0.0, 4.0]),
        "at": np.array([3.0, 2.0, 0.0]),
        "og": np.array([9.0, 9.0, 9.0]),
    }
    assert np.allclose(subword_embedding("cat", table, 2, 2, 3), [2, 1, 2])


def test_a_repeated_piece_counts_twice():
    # "ana" twice and "nan" once: (6 + 6 + 0) / 3.
    table = {"ana": np.array([6.0]), "nan": np.array([0.0])}
    assert np.allclose(subword_embedding("banana", table, 3, 3, 1), [4])


def test_the_whole_word_has_a_vector_of_its_own():
    table = {"<where>": np.array([4.0, 0.0]), "her": np.array([0.0, 2.0])}
    assert np.allclose(subword_embedding("where", table, 3, 4, 2), [2, 1])


def test_nothing_known_gives_zeros():
    got = subword_embedding("qq", {"zz": np.ones(3)}, 2, 3, 3)
    assert np.array_equal(got, np.zeros(3))


def test_a_new_word_lies_close_to_its_relatives():
    # Each piece of "walking" and "table" has a random vector.
    # "walked" shares "<wa", "wal" and "alk" with the first.
    rng = np.random.default_rng(0)
    table = {
        p: rng.normal(size=500)
        for w in ("walking", "table")
        for p in char_ngrams(w, 3, 3)
    }
    new, near, far = (
        subword_embedding(w, table, 3, 3, 500) for w in ("walked", "walking", "table")
    )
    cosine = lambda a, b: a @ b / np.linalg.norm(a) / np.linalg.norm(b)
    # Three random vectors of the 3 and the 8 that are averaged are the same:
    # about 3 / sqrt(3 * 8) = 0.61.
    assert cosine(new, near) > 0.5
    assert abs(cosine(new, far)) < 0.2


def test_the_table_stays_as_it_was():
    table = {"<a>": np.array([1.0, 2.0]), "<a": np.array([3.0, 4.0])}
    subword_embedding("a", table, 2, 3, 2)
    assert np.array_equal(table["<a>"], [1, 2])
    assert np.array_equal(table["<a"], [3, 4])
