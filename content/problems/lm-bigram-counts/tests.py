import numpy as np

from _load import load_solution

bigram_counts = load_solution(__file__).bigram_counts


def test_the_symbols_are_the_mark_and_the_sorted_letters():
    _, itos = bigram_counts(["emma", "ava"])
    assert itos == [".", "a", "e", "m", "v"]


def test_one_word_by_hand():
    counts, _ = bigram_counts(["ab"])
    # .a, ab, b.
    assert np.array_equal(counts, [[0, 1, 0], [0, 0, 1], [1, 0, 0]])


def test_the_row_is_the_first_of_the_two():
    counts, itos = bigram_counts(["ab"])
    assert counts[itos.index("a"), itos.index("b")] == 1
    assert counts[itos.index("b"), itos.index("a")] == 0


def test_a_double_letter_counts_each_time():
    counts, itos = bigram_counts(["aaa"])
    assert counts[1, 1] == 2


def test_no_pair_leads_from_one_word_into_the_next():
    counts, itos = bigram_counts(["ab", "cd"])
    assert counts[itos.index("b"), itos.index("c")] == 0
    assert counts[0, 0] == 0


def test_the_first_row_holds_the_beginnings_and_the_first_column_the_ends():
    counts, itos = bigram_counts(["anna", "adam", "eva"])
    assert dict(zip(itos, counts[0])) == {
        ".": 0,
        "a": 2,
        "d": 0,
        "e": 1,
        "m": 0,
        "n": 0,
        "v": 0,
    }
    assert dict(zip(itos, counts[:, 0])) == {
        ".": 0,
        "a": 2,
        "d": 0,
        "e": 0,
        "m": 1,
        "n": 0,
        "v": 0,
    }


def test_a_word_has_one_pair_more_than_letters():
    words = ["emma", "olivia", "ava", "isabella"]
    counts, _ = bigram_counts(words)
    assert counts.sum() == sum(len(w) + 1 for w in words)
    assert counts.dtype == np.int64
