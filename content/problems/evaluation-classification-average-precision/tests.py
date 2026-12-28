import numpy as np
import pytest
from _load import load_solution

average_precision = load_solution(__file__).average_precision


def downwards(*labels):
    """These labels, from the highest score to the lowest."""
    return average_precision(np.array(labels), -np.arange(float(len(labels))))


def test_the_list_of_the_page():
    assert np.isclose(downwards(1, 0, 1, 0, 0, 1), (1 + 2 / 3 + 3 / 6) / 3)


def test_all_positives_at_the_top():
    assert downwards(1, 1, 0, 0, 0) == 1.0


def test_the_only_positive_at_the_end():
    assert np.isclose(downwards(0, 0, 0, 1), 0.25)


def test_the_top_counts_most():
    assert (
        downwards(1, 0, 0, 0, 1) > downwards(0, 1, 1, 0, 0) > downwards(0, 0, 0, 1, 1)
    )


def test_equal_scores_come_at_the_same_moment():
    y = np.array([1, 0, 1, 0, 0, 1])
    # After the first two places the precision is 1/2.
    got = average_precision(y, np.array([0.9, 0.9, 0.7, 0.6, 0.5, 0.4]))
    assert np.isclose(got, (1 / 2 + 2 / 3 + 3 / 6) / 3)


def test_the_order_in_the_file_does_not_matter():
    s = np.array([0.5, 0.5, 0.5, 0.2])
    assert average_precision(np.array([1, 0, 1, 0]), s) == average_precision(
        np.array([0, 1, 1, 0]), s
    )


def test_one_score_for_all_gives_the_share_of_positives():
    assert np.isclose(
        average_precision(np.array([1, 1, 0, 0, 0, 0, 0, 0]), np.zeros(8)), 0.25
    )


def test_the_scores_need_not_be_sorted():
    got = average_precision(np.array([0, 1, 0, 1]), np.array([0.3, 0.9, 0.8, 0.1]))
    assert np.isclose(got, (1 + 2 / 4) / 2)


def test_it_agrees_with_scikit_learn():
    # From sklearn.metrics.average_precision_score on the same numbers.
    rng = np.random.default_rng(0)
    y, s = rng.integers(0, 2, size=50), rng.integers(0, 12, size=50) / 12
    assert np.isclose(average_precision(y, s), 0.5085065892)


def test_what_cannot_be_answered_is_an_error():
    with pytest.raises(ValueError):
        average_precision(np.array([0, 0]), np.array([0.1, 0.2]))
    with pytest.raises(ValueError):
        average_precision(np.array([0, 1, 1]), np.array([0.1, 0.2]))


def test_the_result_is_a_float_and_nothing_is_changed():
    y, s = np.array([0, 1]), np.array([0.1, 0.2])
    assert type(average_precision(y, s)) is float
    assert np.array_equal(y, [0, 1]) and np.array_equal(s, [0.1, 0.2])
