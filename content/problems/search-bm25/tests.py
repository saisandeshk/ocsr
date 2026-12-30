import math
import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
Search = mod.Search


def slow_score(texts, query, d, k=1.2, b=0.75):
    split = [t.lower().split() for t in texts]
    mean = sum(map(len, split)) / len(split)
    total = 0.0
    for w in query.lower().split():
        n = sum(w in t for t in split)
        f = split[d].count(w)
        if f == 0:
            continue
        rare = math.log(1 + (len(split) - n + 0.5) / (n + 0.5))
        total += rare * f * (k + 1) / (f + k * (1 - b + b * len(split[d]) / mean))
    return total


def test_the_index_counts_each_word_in_each_text():
    search = Search(["red red blue", "", "Blue, green!"])
    assert {w: dict(p) for w, p in search.postings.items()} == {
        "red": {0: 2},
        "blue": {0: 1, 2: 1},
        "green": {2: 1},
    }


def test_one_word_by_hand():
    search = Search(["sun", "sun sun moon", "moon rain"])
    # Two of three texts have the word, and the mean length is 2.
    rare = math.log(1 + 1.5 / 2.5)
    want = {0: rare * 2.2 / (1 + 1.2 * 0.625), 1: rare * 4.4 / (2 + 1.2 * 1.375)}
    result = search.best("sun")
    assert dict(result) == pytest.approx(want) and [n for n, _ in result] == [0, 1]


def test_a_rare_word_beats_a_frequent_one():
    texts = ["common"] * 8 + ["common common common common", "rare"]
    assert Search(texts).best("common rare")[0][0] == 9


def test_equal_texts_are_in_the_order_of_their_numbers():
    search = Search(["b a", "x y", "a b", "a b"])
    assert [n for n, _ in search.best("a")] == [0, 2, 3]
    assert [n for n, _ in search.best("a", 2)] == [0, 2]
    # Two words that are equally rare, in the other order than the texts.
    search = Search(["sun x", "moon y"])
    assert [n for n, _ in search.best("moon sun")] == [0, 1]


def test_words_that_nobody_has_written():
    search = Search(["one two", "two three"])
    assert search.best("whale") == [] and search.best("") == []
    assert search.best("whale one") == search.best("one")
    assert search.best("whale") == []


def test_a_word_twice_in_the_query_counts_twice():
    search = Search(["one two", "two three"])
    assert search.best("one one")[0][1] == pytest.approx(2 * search.best("one")[0][1])


def test_the_two_numbers_can_be_chosen():
    texts = ["a", "a b c d e f", "a a a b b b", "q q"]
    for k, b in ((1.2, 0.0), (2.0, 1.0), (0.0, 0.75)):
        result = dict(Search(texts, k, b).best("a b"))
        want = {d: slow_score(texts, "a b", d, k, b) for d in range(3)}
        assert result == pytest.approx(want)


def test_random_texts_against_the_formula():
    rng = random.Random(0)
    vocabulary = [f"w{i}" for i in range(30)]
    weights = [1 / (i + 1) for i in range(30)]
    texts = [
        " ".join(rng.choices(vocabulary, weights, k=rng.randrange(1, 40)))
        for _ in range(80)
    ]
    search = Search(texts)
    for _ in range(40):
        query = " ".join(rng.choices(vocabulary, k=3))
        want = [(d, slow_score(texts, query, d)) for d in range(80)]
        want = sorted((p for p in want if p[1] > 0), key=lambda p: -p[1])
        result = search.best(query, 80)
        assert [s for _, s in result] == pytest.approx([s for _, s in want])
        assert dict(result) == pytest.approx(dict(want))


def test_a_search_does_not_go_through_all_texts():
    search = Search([f"text number n{i} about nothing" for i in range(4000)])
    began = time.thread_time()
    for i in range(3000):
        assert search.best(f"n{i}")[0][0] == i
    assert time.thread_time() - began < 0.4
