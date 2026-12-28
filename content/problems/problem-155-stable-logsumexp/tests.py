import math
import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
log_sum = _module.log_sum
authors = _module.authors


def test_the_sum_of_ordinary_numbers():
    got = log_sum(np.log([0.5, 0.25, 0.125]))
    assert np.isclose(got, math.log(0.875)) and isinstance(got, float)


def test_a_single_number_is_its_own_sum():
    assert log_sum(np.array([-3000.0])) == -3000 and log_sum(np.array([3000.0])) == 3000


def test_very_small_and_very_large_numbers():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert np.isclose(
            log_sum(np.array([-1000.0, -1000.0, -1001.0])),
            -1000 + math.log(2 + 1 / math.e),
        )
        assert np.isclose(log_sum(np.full(8, 5000.0)), 5000 + math.log(8))
        assert np.isclose(log_sum(np.array([-4000.0, 4000.0])), 4000)


def test_impossible_entries_add_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert np.isclose(log_sum(np.array([-np.inf, -2.0, -np.inf])), -2)
        assert log_sum(np.array([-np.inf, -np.inf])) == -np.inf


def test_two_authors_and_two_words():
    # The page has the probabilities 0.06 and 0.02.
    got = authors(np.log([[0.2, 0.3], [0.1, 0.2]]))
    assert got.shape == (2,) and np.allclose(got, [0.75, 0.25])


def test_a_long_page_and_three_authors():
    rng = np.random.default_rng(0)
    log_words = np.log(rng.uniform(0.0009, 0.0011, size=(3, 2000)))
    total = [sum(row) for row in log_words.tolist()]
    want = [1 / sum(math.exp(b - a) for b in total) for a in total]
    got = authors(log_words)
    assert np.allclose(got, want) and np.isclose(got.sum(), 1)


def test_who_never_uses_a_word_did_not_write_it():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = authors(np.array([[-1.0, -np.inf], [-900.0, -900.0], [-900.0, -900.0]]))
    assert np.allclose(got, [0, 0.5, 0.5])


def test_nothing_is_changed():
    logs, words = np.array([-1.0, -2.0]), np.array([[-1.0, -2.0], [-3.0, -4.0]])
    log_sum(logs)
    authors(words)
    assert logs.tolist() == [-1, -2] and words.tolist() == [[-1, -2], [-3, -4]]
