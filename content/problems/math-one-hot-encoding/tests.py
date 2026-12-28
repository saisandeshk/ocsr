import time

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
learn_words = _module.learn_words
encode = _module.encode


def test_the_words_come_once_and_in_order():
    assert learn_words(["Rome", "Oslo", "Berlin", "Rome", "Oslo"]) == [
        "Berlin",
        "Oslo",
        "Rome",
    ]


def test_rare_words_are_left_out():
    column = ["a", "b", "b", "c", "c", "c"]
    assert (
        learn_words(column, least=2) == ["b", "c"]
        and learn_words(column, least=4) == []
    )


def test_a_1_in_the_column_of_the_word():
    got = encode(["b", "a", "b"], ["a", "b", "c"])
    assert got.tolist() == [[0, 1, 0], [1, 0, 0], [0, 1, 0]] and got.dtype == float


def test_an_unknown_word_gets_a_row_of_zeros():
    assert encode(["x", "a"], ["a", "b"]).tolist() == [[0, 0], [1, 0]]


def test_the_columns_do_not_depend_on_the_new_table():
    words = learn_words(["Rome", "Oslo", "Berlin"])
    assert encode(["Rome"], words).tolist() == [[0, 0, 1]]


def test_the_order_of_the_words_is_that_of_the_list():
    assert encode(["a", "b"], ["b", "a"]).tolist() == [[0, 1], [1, 0]]


def test_no_rows_and_no_words():
    assert (
        encode([], ["a", "b"]).shape == (0, 2)
        and encode(["a"], []).shape == (1, 0)
        and learn_words([]) == []
    )


def test_capitals_and_blanks_make_another_word():
    assert learn_words(["rome", "Rome", " rome"]) == [" rome", "Rome", "rome"]


def test_arrays_of_texts_are_taken_too():
    column = np.array(["b", "a", "b"])
    assert encode(column, learn_words(column)).tolist() == [[0, 1], [1, 0], [0, 1]]


def test_many_rows_and_many_words():
    words = [f"word{i:05d}" for i in range(2000)]
    column = [words[(i * 7919) % 2000] for i in range(5000)]
    start = time.thread_time()
    got = encode(column, words)
    took = time.thread_time() - start
    assert got.sum() == 5000 and got[1, 7919 % 2000] == 1 and took < 0.5, (
        f"{took:.2f} seconds"
    )
