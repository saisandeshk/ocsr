import random

from _load import load_solution

_module = load_solution(__file__)
vocabulary_for = _module.vocabulary_for
unknown_share = _module.unknown_share


def test_one_frequent_word_covers_half():
    assert vocabulary_for(["a", "b", "a", "c"], 0.5) == ["a"]


def test_the_most_frequent_word_comes_first():
    words = ["x"] * 2 + ["y"] * 5 + ["z"] * 3
    assert vocabulary_for(words, 0.8) == ["y", "z"]


def test_equally_frequent_words_come_in_alphabetical_order():
    assert vocabulary_for(["pear", "fig", "apple", "fig", "pear"], 1.0) == [
        "fig",
        "pear",
        "apple",
    ]


def test_a_share_that_is_reached_exactly_is_enough():
    assert vocabulary_for(["a"] * 55 + ["b"] * 45, 0.55) == ["a"]


def test_no_coverage_needs_no_words_and_full_coverage_needs_all():
    words = "one two two three three three".split()
    assert vocabulary_for(words, 0) == []
    assert vocabulary_for(words, 1) == ["three", "two", "one"]


def test_the_list_is_as_short_as_it_can_be():
    words = [f"w{rank}" for rank in range(1, 400) for _ in range(1000 // rank)]
    random.Random(0).shuffle(words)
    for coverage in (0.2, 0.5, 0.9):
        got = vocabulary_for(words, coverage)
        assert 1 - unknown_share(words, got) >= coverage - 1e-12
        assert 1 - unknown_share(words, got[:-1]) < coverage


def test_the_unknown_share_counts_places_and_not_different_words():
    assert unknown_share(["new", "a", "new", "new"], ["a", "b"]) == 0.75
    assert unknown_share(["a", "The", "the", "a"], ["the", "a"]) == 0.25


def test_an_empty_text_has_nothing_unknown():
    assert vocabulary_for([], 0.9) == []
    assert unknown_share([], ["a"]) == 0.0
