import warnings

import numpy as np
from solution import keep_probability, share_afterwards, thin_out


def test_a_common_word_stays_with_the_root_of_t_over_its_share():
    # Shares of 0.9 and 0.1
    np.testing.assert_allclose(keep_probability(np.array([90, 10]), 0.1), [1 / 3, 1.0])


def test_rare_words_always_stay():
    keep = keep_probability(np.array([10_000, 5, 1]), 1e-2)
    np.testing.assert_allclose(keep[1:], 1)


def test_the_length_of_the_text_plays_no_part():
    counts = np.array([700, 200, 100])
    np.testing.assert_allclose(
        keep_probability(counts * 1000, 1e-2), keep_probability(counts, 1e-2)
    )


def test_words_that_never_occur_cause_no_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        keep = keep_probability(np.array([4, 0, 4]), 0.125)
    np.testing.assert_allclose(keep, [0.5, 1, 0.5])


def test_what_is_left_keeps_its_order():
    text = np.array([3, 0, 1, 0, 2, 0, 3])
    keep = np.array([0.0, 1.0, 1.0, 1.0])
    assert thin_out(text, keep, np.random.default_rng(0)).tolist() == [3, 1, 2, 3]


def test_each_token_is_decided_by_its_own_number():
    class Given:
        def random(self, n):
            return np.array([0.1, 0.6, 0.4, 0.9])[:n]

    assert thin_out(np.array([5, 5, 5, 5]), np.full(6, 0.5), Given()).tolist() == [5, 5]


def test_the_share_afterwards_is_what_a_long_text_shows():
    counts = np.array([80_000, 15_000, 4000, 1000])
    text = np.repeat(np.arange(4), counts)
    left = thin_out(text, keep_probability(counts, 0.005), np.random.default_rng(1))
    share = share_afterwards(counts, 0.005)
    np.testing.assert_allclose(share.sum(), 1)
    np.testing.assert_allclose(
        np.bincount(left, minlength=4) / len(left), share, atol=0.01
    )


def test_a_hundred_times_as_common_becomes_ten_times():
    share = share_afterwards(np.array([10_000, 100]), 1e-4)
    np.testing.assert_allclose(share[0] / share[1], 10)


def test_the_text_and_the_counts_stay_as_they_were():
    counts, text = np.array([8, 2]), np.array([0, 1, 0])
    thin_out(text, keep_probability(counts, 0.1), np.random.default_rng(0))
    assert counts.tolist() == [8, 2] and text.tolist() == [0, 1, 0]
