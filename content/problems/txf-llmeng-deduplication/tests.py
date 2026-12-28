import random
import time

import pytest
from solution import candidates, number, shingles, signature


def test_pieces_are_words_in_a_row_and_each_counts_once():
    assert shingles("a b a b", 2) == {("a", "b"), ("b", "a")}
    assert shingles("so  it\nis", 1) == {("so",), ("it",), ("is",)}


def test_a_short_text_is_one_piece():
    assert shingles("hello there", 5) == {("hello", "there")}
    assert shingles("", 3) == set()


def test_the_signature_holds_the_smallest_numbers():
    pieces = {("a",), ("b",), ("c", "d")}
    assert signature(pieces, [3, 8]) == [
        min(number(p, s) for p in pieces) for s in (3, 8)
    ]


def test_the_share_of_equal_places_estimates_the_similarity():
    words = [f"w{i}" for i in range(300)]
    a, b = {(w,) for w in words[:200]}, {(w,) for w in words[100:]}
    x, y = signature(a, range(600)), signature(b, range(600))
    # 100 in common, 300 in all
    assert sum(p == q for p, q in zip(x, y)) / 600 == pytest.approx(1 / 3, abs=0.07)


def test_pages_that_agree_in_one_band_are_a_pair():
    marks = [[1, 2, 3, 4], [1, 2, 9, 9], [7, 7, 3, 4], [1, 5, 3, 5]]
    assert candidates(marks, bands=2) == {(0, 1), (0, 2)}
    assert candidates(marks, bands=1) == set()
    assert candidates(marks, bands=4) == {(0, 1), (0, 2), (0, 3), (1, 3), (2, 3)}


def test_the_same_numbers_in_different_bands_are_no_pair():
    assert candidates([[1, 2, 5, 6], [5, 6, 1, 2]], bands=2) == set()


def test_three_pages_in_a_drawer_are_three_pairs():
    assert candidates([[4, 4], [4, 4], [4, 4]], bands=1) == {(0, 1), (0, 2), (1, 2)}


def test_many_pages_are_not_compared_with_each_other():
    rng = random.Random(0)
    marks = [[rng.getrandbits(60) for _ in range(16)] for _ in range(20_000)]
    marks[19_999] = marks[17][:4] + marks[19_999][4:]
    begin = time.thread_time()
    assert candidates(marks, bands=4) == {(17, 19_999)}
    assert time.thread_time() - begin < 5


def test_near_doubles_are_found_from_text_to_pair():
    base = " ".join(f"word{i % 37} and{i % 11}" for i in range(60))
    texts = [base, base.replace("word5 ", "other "), "something else " * 9]
    marks = [signature(shingles(t, 3), range(64)) for t in texts]
    assert candidates(marks, bands=16) == {(0, 1)}
