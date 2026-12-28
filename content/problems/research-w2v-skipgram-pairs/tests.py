import time
import warnings

import numpy as np
from solution import neighbor_counts, ppmi


def by_loops(ids, window, vocab):
    table = np.zeros((vocab, vocab))
    for i in range(len(ids)):
        for j in range(len(ids)):
            if i != j and abs(i - j) <= window:
                table[ids[i], ids[j]] += 1
    return table


def test_neighbors_count_in_both_directions():
    np.testing.assert_array_equal(
        neighbor_counts(np.array([0, 1, 2]), 1, 3), [[0, 1, 0], [1, 0, 1], [0, 1, 0]]
    )


def test_a_pair_that_comes_again_is_counted_again():
    counts = neighbor_counts(np.array([0, 1, 0, 1]), 1, 2)
    np.testing.assert_array_equal(counts, [[0, 3], [3, 0]])


def test_a_word_can_be_its_own_neighbor_at_another_place():
    np.testing.assert_array_equal(neighbor_counts(np.array([5, 5]), 1, 6)[5, 5], 2)


def test_the_counts_agree_with_looking_at_every_pair():
    ids = np.random.default_rng(0).integers(0, 6, size=60)
    for window in (1, 3, 10, 200):
        np.testing.assert_array_equal(
            neighbor_counts(ids, window, 7), by_loops(ids, window, 7)
        )


def test_ppmi_compares_with_chance():
    counts = np.array([[0.0, 4.0], [4.0, 8.0]])
    # S = 16, rows 4 and 12: 4 * 16 / (4 * 12) and 8 * 16 / (12 * 12), which is below 1
    np.testing.assert_allclose(ppmi(counts), [[0, np.log(4 / 3)], [np.log(4 / 3), 0]])


def test_words_that_meet_as_by_chance_get_zero():
    counts = np.outer([1.0, 2.0, 3.0], [4.0, 5.0])
    np.testing.assert_allclose(ppmi(counts), 0, atol=1e-12)


def test_words_that_never_occur_give_zeros_and_no_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        table = ppmi(neighbor_counts(np.array([0, 2, 0]), 1, 4))
    assert np.isfinite(table).all()
    assert not table[1].any() and not table[:, 3].any()


def test_a_long_text_takes_no_loop_over_its_words():
    ids = np.random.default_rng(1).integers(0, 50, size=100_000)
    begin = time.thread_time()
    counts = neighbor_counts(ids, 5, 50)
    assert time.thread_time() - begin < 2
    assert counts.sum() == 2 * sum(100_000 - d for d in range(1, 6))
