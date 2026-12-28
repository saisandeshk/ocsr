import warnings

import numpy as np

from _load import load_solution

average_nll = load_solution(__file__).average_nll

ITOS = [".", "a", "b"]


def test_a_word_by_hand():
    probs = np.array([[0.1, 0.5, 0.4], [0.2, 0.7, 0.1], [0.25, 0.25, 0.5]])
    # .a, ab, b. have 0.5, 0.1 and 0.25.
    want = -(np.log(0.5) + np.log(0.1) + np.log(0.25)) / 3
    assert np.isclose(average_nll(["ab"], probs, ITOS), want)


def test_a_model_that_knows_nothing_has_the_logarithm_of_the_vocabulary():
    assert np.isclose(
        average_nll(["ab", "ba", "a"], np.full((3, 3), 1 / 3), ITOS), np.log(3)
    )


def test_a_sure_and_right_model_has_no_loss():
    probs = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])
    assert average_nll(["ab"] * 3, probs, ITOS) == 0.0


def test_the_mean_is_over_the_pairs_and_not_over_the_words():
    probs = np.array([[0.0, 0.5, 0.5], [0.5, 0.5, 0.0], [0.125, 0.0, 0.875]])
    # "aaaaaa" has seven pairs of 1/2. "b" has one of 1/2 and one of 1/8.
    want = (8 * np.log(2) + np.log(8)) / 9
    assert np.isclose(average_nll(["aaaaaa", "b"], probs, ITOS), want)


def test_the_beginning_and_the_end_count():
    probs = np.array([[0.5, 0.25, 0.25], [0.125, 0.875, 0.0], [1.0, 0.0, 0.0]])
    assert np.isclose(average_nll(["a"], probs, ITOS), (np.log(4) + np.log(8)) / 2)


def test_something_impossible_makes_the_loss_infinite():
    probs = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert average_nll(["a", "ab"], probs, ITOS) == float("inf")


def test_a_long_text_does_not_become_too_small_to_hold():
    probs = np.full((3, 3), 1 / 3)
    got = average_nll(["ab" * 5000], probs, ITOS)
    assert isinstance(got, float)
    assert np.isclose(got, np.log(3))
