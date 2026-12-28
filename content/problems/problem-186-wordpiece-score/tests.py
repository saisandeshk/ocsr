from fractions import Fraction

import pytest
from _load import load_solution

_module = load_solution(__file__)
pair_scores = _module.pair_scores
next_piece = _module.next_piece


def corpus(**counts):
    return {(w[0], *("##" + c for c in w[1:])): n for w, n in counts.items()}


def test_a_single_word_that_appears_once():
    assert pair_scores(corpus(on=1)) == {("o", "##n"): 1.0}
    assert next_piece(corpus(on=1)) == "on"


def test_a_frequent_word_counts_as_often_as_it_appears():
    # o: 4, ##n: 4 + 6, the pair: 4
    assert pair_scores(corpus(on=4, an=6))["o", "##n"] == pytest.approx(4 / (4 * 10))


def test_a_piece_that_stands_twice_in_a_word_counts_twice():
    scores = pair_scores(corpus(see=3))
    assert scores["s", "##e"] == pytest.approx(3 / (3 * 6))
    assert scores["##e", "##e"] == pytest.approx(3 / (6 * 6))


def test_a_piece_at_the_start_is_not_the_one_inside():
    scores = pair_scores(corpus(noon=1))
    assert scores["n", "##o"] == pytest.approx(1 / 2) and scores[
        "##o", "##n"
    ] == pytest.approx(1 / 2)


def test_the_words_of_the_hugging_face_course():
    # The most frequent pair is ##u ##g with 20. The best one is ##g ##s: 5 / (20 * 5).
    words = corpus(hug=10, pug=5, pun=12, bun=4, hugs=5)
    scores = pair_scores(words)
    assert scores["##u", "##g"] == pytest.approx(20 / (36 * 20))
    assert scores["##g", "##s"] == pytest.approx(1 / 20)
    assert next_piece(words) == "##gs"


def test_among_equal_scores_the_more_frequent_pair_wins():
    # a ##b: 1 / (1 * 4) and c ##d: 2 / (2 * 4) are both a quarter.
    words = {("a", "##b"): 1, ("x", "##b"): 3, ("c", "##d"): 2, ("y", "##d"): 2}
    scores = pair_scores(words)
    assert scores["a", "##b"] == scores["c", "##d"] == 0.25
    words = {("a", "##b"): 1, ("##b",): 3, ("c", "##d"): 2, ("##d",): 2}
    assert next_piece(words) == "cd"


def test_among_equal_pairs_the_first_in_order_wins():
    assert next_piece(corpus(to=2, by=2, no=1)) == "by"


def test_pieces_that_are_glued_already_go_on():
    words = {
        ("qu", "##i", "##t"): 2,
        ("qu", "##e", "##e", "##n"): 2,
        ("s", "##i", "##t"): 1,
    }
    expected = {}
    pieces = [p for w, n in words.items() for p in w * n]
    for w, n in words.items():
        for pair in zip(w, w[1:]):
            expected[pair] = expected.get(pair, 0) + n
    for (a, b), n in expected.items():
        assert pair_scores(words)[a, b] == pytest.approx(
            float(Fraction(n, pieces.count(a) * pieces.count(b)))
        )
    assert next_piece(words) == "##it"


def test_the_corpus_stays_as_it_was():
    words = corpus(ten=2, tea=1)
    next_piece(words)
    assert words == corpus(ten=2, tea=1)
