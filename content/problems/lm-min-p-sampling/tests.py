import numpy as np

from _load import load_solution

min_p_filter = load_solution(__file__).min_p_filter


def test_a_bar_at_a_fifth_of_the_best():
    # The bar lies at 0.12.
    got = min_p_filter(np.array([0.07, 0.6, 0.03, 0.3]), 0.2)
    assert np.allclose(got, [0, 2 / 3, 0, 1 / 3])


def test_the_bar_falls_when_the_model_is_unsure():
    sure = min_p_filter(np.array([0.8, 0.1, 0.05, 0.05]), 0.5)
    unsure = min_p_filter(np.array([0.3, 0.3, 0.24, 0.16]), 0.5)
    assert np.allclose(sure, [1, 0, 0, 0])
    assert np.allclose(unsure, [0.3, 0.3, 0.24, 0.16])


def test_exactly_at_the_bar_is_kept():
    got = min_p_filter(np.array([0.5, 0.25, 0.125, 0.125]), 0.5)
    assert np.allclose(got, [2 / 3, 1 / 3, 0, 0])


def test_the_two_ends_of_min_p():
    probs = np.array([0.4, 0.2, 0.4])
    assert np.allclose(min_p_filter(probs, 0.0), probs)
    assert np.allclose(min_p_filter(probs, 1.0), [0.5, 0, 0.5])


def test_each_row_has_its_own_bar():
    probs = np.array([[0.9, 0.06, 0.04], [0.2, 0.42, 0.38]])
    got = min_p_filter(probs, 0.45)  # bars at 0.405 and at 0.189
    assert got.shape == (2, 3)
    assert np.allclose(got, [[1, 0, 0], [0.2, 0.42, 0.38]])


def test_as_many_texts_as_tokens():
    # Three rows of three: here a bar on the wrong axis still has a shape that fits.
    probs = np.array([[0.8, 0.1, 0.1], [0.1, 0.2, 0.7], [0.3, 0.3, 0.4]])
    want = np.array([min_p_filter(row, 0.25) for row in probs])
    assert np.allclose(min_p_filter(probs, 0.25), want)
    assert np.allclose(want, [[1, 0, 0], [0, 2 / 9, 7 / 9], [0.3, 0.3, 0.4]])


def test_every_row_adds_up_to_1():
    probs = np.random.default_rng(1).dirichlet(np.full(60, 0.2), size=7)
    assert np.allclose(min_p_filter(probs, 0.1).sum(axis=-1), 1.0)


def test_the_number_of_bad_tokens_does_not_count():
    # Scores 10, 9 and 8 at temperature 2, and 997 tokens with a score of 2.
    z = np.array([10.0, 9.0, 8.0] + [2.0] * 997) / 2
    probs = np.exp(z) / np.exp(z).sum()
    assert probs[:3].sum() < 0.1
    assert np.flatnonzero(min_p_filter(probs, 0.1)).tolist() == [0, 1, 2]


def test_the_probabilities_are_left_as_they_were():
    probs = np.array([[0.7, 0.2, 0.1]])
    min_p_filter(probs, 0.5)
    assert np.array_equal(probs, [[0.7, 0.2, 0.1]])
