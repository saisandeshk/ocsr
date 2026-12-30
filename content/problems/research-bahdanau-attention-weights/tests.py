import numpy as np

from _load import load_solution

attention_weights = load_solution(__file__).attention_weights


def _strict():
    return np.errstate(over="raise", divide="raise", invalid="raise")


def test_three_words_by_hand():
    # The scores are the logarithms of 1, 3 and 4.
    assert np.allclose(
        attention_weights(np.log([1.0, 3.0, 4.0])), [1 / 8, 3 / 8, 4 / 8]
    )


def test_a_hidden_word_leaves_its_share_to_the_others():
    got = attention_weights(np.log([1.0, 3.0, 4.0]), np.array([True, True, False]))
    assert np.allclose(got, [1 / 4, 3 / 4, 0])
    assert got[2] == 0


def test_every_row_has_a_length_of_its_own():
    scores = np.random.default_rng(0).normal(size=(3, 5))
    lengths = np.array([5, 2, 3])
    got = attention_weights(scores, np.arange(5) < lengths[:, None])
    for row, weights, n in zip(scores, got, lengths):
        assert np.allclose(weights[:n], np.exp(row[:n]) / np.exp(row[:n]).sum())
        assert np.all(weights[n:] == 0)


def test_what_stands_in_the_filling_does_not_matter():
    real = np.array([True, False, True])
    for filling in (0.0, 1e300, -1e300, np.inf, np.nan):
        with _strict():
            got = attention_weights(np.array([0.0, filling, np.log(3.0)]), real)
        assert np.allclose(got, [1 / 4, 0, 3 / 4])


def test_an_empty_row_has_no_weights():
    real = np.array([[True, True, False], [False, False, False]])
    with _strict():
        got = attention_weights(np.array([[0.0, 0.0, 7.0], [1.0, 2.0, 3.0]]), real)
    assert np.allclose(got, [[0.5, 0.5, 0], [0, 0, 0]])


def test_large_scores_do_not_overflow():
    with _strict():
        assert np.allclose(attention_weights(np.array([1000.0, 1000.0])), [0.5, 0.5])
        assert np.allclose(attention_weights(np.array([-1000.0, -1000.0])), [0.5, 0.5])
        assert np.allclose(attention_weights(np.array([1000.0, 0.0])), [1, 0])
        # Side by side: each row has a largest score of its own.
        both = np.array([[1000.0, 1000.0], [-1000.0, -1000.0]])
        assert np.allclose(attention_weights(both), 0.5)


def test_large_scores_beside_an_empty_row():
    real = np.array([[True, True], [False, False]])
    with _strict():
        got = attention_weights(np.array([[-1000.0, -1000.0], [5.0, 5.0]]), real)
    assert np.allclose(got, [[0.5, 0.5], [0, 0]])


def test_one_row_of_booleans_counts_for_all():
    scores = np.random.default_rng(1).normal(size=(2, 4, 3))
    real = np.array([True, False, True])
    got = attention_weights(scores, real)
    assert got.shape == (2, 4, 3)
    assert np.all(got[..., 1] == 0)
    assert np.allclose(got.sum(axis=-1), 1)


def test_the_arrays_stay_as_they_were():
    scores, real = (
        np.array([[1.0, 2.0], [3.0, 4.0]]),
        np.array([[True, False], [False, False]]),
    )
    attention_weights(scores, real)
    assert np.array_equal(scores, [[1, 2], [3, 4]])
    assert np.array_equal(real, [[True, False], [False, False]])
