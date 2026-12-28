import random

from _load import load_solution

merge_and_update = load_solution(__file__).merge_and_update


def counted(*words):
    """Every pair of neighbors, one by one."""
    counts = {}
    for word in words:
        for i in range(len(word) - 1):
            counts[word[i], word[i + 1]] = counts.get((word[i], word[i + 1]), 0) + 1
    return counts


def test_one_place_in_the_middle():
    word, counts = merge_and_update(list("xaby"), counted("xaby"), ("a", "b"))
    assert word == ["x", "ab", "y"]
    assert dict(counts) == {("x", "ab"): 1, ("ab", "y"): 1}


def test_a_word_that_is_glued_to_a_single_piece_has_no_pairs():
    word, counts = merge_and_update(["a", "b"], counted("ab"), ("a", "b"))
    assert word == ["ab"] and dict(counts) == {}


def test_places_at_both_ends():
    word, counts = merge_and_update(list("abxab"), counted("abxab"), ("a", "b"))
    assert word == ["ab", "x", "ab"]
    assert dict(counts) == {("ab", "x"): 1, ("x", "ab"): 1}


def test_two_places_side_by_side():
    word, counts = merge_and_update(list("banana"), counted("banana"), ("a", "n"))
    assert word == ["b", "an", "an", "a"]
    assert dict(counts) == {("b", "an"): 1, ("an", "an"): 1, ("an", "a"): 1}


def test_a_run_of_the_same_piece():
    for n in range(2, 8):
        word, counts = merge_and_update(["a"] * n, counted("a" * n), ("a", "a"))
        assert word == ["aa"] * (n // 2) + ["a"] * (n % 2)
        assert dict(counts) == counted(word)


def test_the_pairs_of_other_words_stay():
    others = ["bat", "tab", "at"]
    word, counts = merge_and_update(list("cat"), counted("cat", *others), ("a", "t"))
    assert word == ["c", "at"]
    assert dict(counts) == counted(word, *others)


def test_a_pair_that_is_not_there_changes_nothing():
    word, counts = merge_and_update(list("dog"), counted("dog", "cat"), ("a", "t"))
    assert word == ["d", "o", "g"] and dict(counts) == counted("dog", "cat")


def test_a_corpus_word_by_word_over_many_merges():
    rng = random.Random(1)
    words = [[rng.choice("abc") for _ in range(rng.randint(1, 30))] for _ in range(20)]
    counts = counted(*words)
    for _ in range(12):
        pair = max(counts, key=lambda p: (counts[p], p))
        for i, word in enumerate(words):
            words[i], counts = merge_and_update(word, counts, pair)
        assert dict(counts) == counted(*words)
        assert pair not in counts


def test_what_was_passed_in_stays():
    word, counts = list("abab"), counted("abab")
    merge_and_update(word, counts, ("a", "b"))
    assert word == list("abab") and counts == counted("abab")
