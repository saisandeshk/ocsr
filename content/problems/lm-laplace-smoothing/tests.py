import numpy as np

from _load import load_solution

smoothed_probabilities = load_solution(__file__).smoothed_probabilities


def test_a_table_by_hand():
    got = smoothed_probabilities(np.array([[3, 1], [0, 0]]))
    assert np.allclose(got, [[4 / 6, 2 / 6], [1 / 2, 1 / 2]])


def test_every_row_adds_up_to_1():
    counts = np.random.default_rng(0).integers(0, 50, size=(7, 7))
    for alpha in (0.01, 1.0, 30.0):
        assert np.allclose(smoothed_probabilities(counts, alpha).sum(axis=1), 1)


def test_nothing_is_impossible():
    got = smoothed_probabilities(np.array([[1000, 0], [0, 1000]]), alpha=0.5)
    assert (got > 0).all()
    assert np.isclose(got[0, 1], 0.5 / 1001)


def test_each_row_is_divided_by_its_own_sum():
    # Rows that differ much: divided by the wrong sums, the first would be far from 1.
    got = smoothed_probabilities(np.array([[98, 0], [0, 0]]))
    assert np.allclose(got, [[0.99, 0.01], [0.5, 0.5]])


def test_a_small_alpha_believes_the_counts():
    got = smoothed_probabilities(np.array([[3, 1, 0]] * 3), alpha=1e-9)
    assert np.allclose(got, [[0.75, 0.25, 0]] * 3)


def test_a_large_alpha_forgets_them():
    got = smoothed_probabilities(np.array([[3, 1, 0]] * 3), alpha=1e9)
    assert np.allclose(got, 1 / 3)


def test_a_row_that_has_seen_much_changes_least():
    few, many = np.array([[3, 1], [0, 1]]), np.array([[3000, 1000], [0, 1]])
    moved = [abs(smoothed_probabilities(c)[0, 0] - 0.75) for c in (few, many)]
    assert moved[1] < moved[0] / 100


def test_the_counts_stay_as_they_were():
    counts = np.array([[3, 1], [0, 0]])
    smoothed_probabilities(counts)
    assert np.array_equal(counts, [[3, 1], [0, 0]])
