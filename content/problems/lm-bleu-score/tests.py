import math

import pytest
from solution import bleu, matches

CAT = "the cat sat on the mat".split()


def test_a_word_counts_at_most_as_often_as_in_the_reference():
    assert matches(["the"] * 7, "the cat is on the mat".split(), 1) == (2, 7)


def test_pieces_of_two_words_have_to_stand_together():
    # the cat, cat on, on the: the first and the last are there
    assert matches("the cat on the".split(), CAT, 2) == (2, 3)


def test_a_sentence_that_is_too_short_has_no_pieces():
    assert matches(["the", "cat"], CAT, 3) == (0, 0)
    assert matches([], CAT, 1) == (0, 0)


def test_the_same_sentence_gets_the_full_score():
    assert bleu([CAT], [CAT]) == pytest.approx(1.0)


def test_a_short_translation_pays_for_what_is_missing():
    # All pieces agree, 4 words instead of 6
    assert bleu([CAT[:4]], [CAT]) == pytest.approx(math.exp(1 - 6 / 4))


def test_a_long_translation_only_loses_in_its_pieces():
    # 6 of 7 words, 5 of 6 pairs, 4 of 5 triples and 3 of 4 fours
    want = (6 / 7 * 5 / 6 * 4 / 5 * 3 / 4) ** (1 / 4)
    assert bleu([[*CAT, "yesterday"]], [CAT]) == pytest.approx(want)


def test_the_counts_are_added_up_over_all_sentences():
    second, reference = "a dog ran".split(), "one dog ran".split()
    # 6 + 2 of 9 words, 5 + 1 of 7 pairs
    want = (8 / 9 * 6 / 7) ** (1 / 2)
    assert bleu([CAT, second], [CAT, reference], max_n=2) == pytest.approx(want)


def test_the_length_is_that_of_the_whole_collection():
    # One is too short by two, the other too long by two: together there is no penalty
    a, b = "a b c d".split(), "e f g h i j".split()
    score = bleu([a[:2], [*b, "x", "y"]], [a, b], max_n=1)
    assert score == pytest.approx(8 / 10)


def test_no_agreement_for_one_length_gives_zero():
    assert bleu(["mat the on sat cat the".split()], [CAT], max_n=4) == 0.0
    assert bleu(["the cat".split()], [CAT]) == 0.0


def test_translations_without_words_get_zero():
    assert bleu([[], []], [CAT, CAT]) == 0.0
