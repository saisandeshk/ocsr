import math

from _load import load_solution

mod = load_solution(__file__)
words_read, times_less = mod.words_read, mod.times_less


def test_two_words_and_eight_new_ones():
    # 2 + 3 + ... + 9, against 2 and then 7 times 1.
    assert words_read(2, 8, cache=False) == 44 and words_read(2, 8, cache=True) == 9


def test_a_single_new_word_needs_no_cache():
    assert words_read(7, 1, True) == words_read(7, 1, False) == 7


def test_it_agrees_with_the_formula():
    for p, n in ((1, 1), (3, 10), (50, 200)):
        assert words_read(p, n, False) == n * p + n * (n - 1) // 2
        assert words_read(p, n, True) == p + n - 1


def test_a_text_that_fills_the_window_still_fits():
    # Lengths 3, 4, 5 with a window of 5: the cache works to the end.
    assert words_read(3, 3, True, window=5) == 5
    # One word more, and all 5 are read again.
    assert words_read(3, 4, True, window=5) == 10


def test_without_a_cache_the_window_limits_every_step():
    assert words_read(3, 5, False, window=5) == 3 + 4 + 5 + 5 + 5


def test_a_prompt_longer_than_the_window():
    assert words_read(9, 3, False, window=4) == words_read(9, 3, True, window=4) == 12


def test_how_many_times_less():
    assert math.isclose(times_less(2, 8), 44 / 9) and times_less(5, 1) == 1
    assert times_less(10, 1000) > 500 > 1.1 > times_less(10, 1000, window=128)


def test_a_large_window_changes_nothing():
    assert words_read(20, 100, True, window=1000) == words_read(20, 100, True)
