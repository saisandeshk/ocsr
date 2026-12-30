import random
from itertools import combinations

import pytest
from solution import in_common, rouge_l


def stands_in(words, text):
    rest = iter(text)
    return all(word in rest for word in words)


def by_trying_all(a, b):
    return next(
        n
        for n in range(len(a), -1, -1)
        if any(stands_in(c, b) for c in combinations(a, n))
    )


def test_gaps_are_allowed_and_the_order_counts():
    assert in_common("a x b y c".split(), "a b z c".split()) == ["a", "b", "c"]
    assert in_common("b a".split(), "x a".split()) == ["a"]


def test_the_list_stands_in_both_texts_and_is_the_longest():
    rng = random.Random(0)
    for _ in range(60):
        a, b = (
            [rng.choice("abcd") for _ in range(rng.randint(0, 8))] for _ in range(2)
        )
        words = in_common(a, b)
        assert stands_in(words, a) and stands_in(words, b)
        assert len(words) == by_trying_all(a, b)


def test_a_word_that_comes_twice_counts_twice_only_in_both():
    assert in_common(["the", "the", "the"], ["the", "cat", "the"]) == ["the", "the"]
    assert in_common("the cat the the".split(), ["the", "cat"]) == ["the", "cat"]


def test_precision_and_recall_divide_by_their_own_text():
    # Three words in common, of four and of six
    precision, recall, f1 = rouge_l("a b c x".split(), "a b y c z w".split())
    assert (precision, recall) == pytest.approx((3 / 4, 3 / 6))
    assert f1 == pytest.approx(0.6)


def test_the_same_text_gets_the_full_score():
    assert rouge_l(["so", "it", "is"], ["so", "it", "is"]) == pytest.approx((1, 1, 1))


def test_nothing_in_common_gives_three_zeros():
    assert rouge_l(["a"], ["b"]) == (0, 0, 0)
    assert rouge_l([], ["b"]) == (0, 0, 0)
    assert rouge_l(["a"], []) == (0, 0, 0)
    assert in_common([], []) == []


def test_long_texts_take_a_table_and_not_forever():
    a = [str(i % 7) for i in range(700)]
    b = [str(i % 5) for i in range(700)]
    words = in_common(a, b)
    assert stands_in(words, a) and stands_in(words, b)
    assert len(words) >= 300


def test_neither_text_is_changed():
    a, b = ["a", "b"], ["b", "c"]
    in_common(a, b)
    assert (a, b) == (["a", "b"], ["b", "c"])
