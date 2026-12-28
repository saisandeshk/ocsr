import numpy as np
import pytest
from solution import place_vectors, table_gradient

rng = np.random.default_rng(0)
TABLE = rng.normal(size=(8, 3))


def test_a_text_begins_with_the_first_row():
    np.testing.assert_array_equal(place_vectors(TABLE, 0, 5), TABLE[:5])


def test_a_new_word_gets_the_place_behind_all_others():
    np.testing.assert_array_equal(place_vectors(TABLE, 6, 1), TABLE[6:7])
    np.testing.assert_array_equal(place_vectors(TABLE, 5, 3), TABLE[5:])


def test_a_place_behind_the_end_is_an_error():
    for start, length in ((0, 9), (8, 1), (7, 2), (20, 1)):
        with pytest.raises(ValueError):
            place_vectors(TABLE, start, length)


def test_no_words_need_no_rows():
    assert place_vectors(TABLE, 0, 0).shape == (0, 3)
    assert place_vectors(TABLE, 8, 0).shape == (0, 3)


def test_all_texts_add_to_the_row_of_a_place():
    grad = rng.normal(size=(4, 5, 3))
    np.testing.assert_allclose(table_gradient(grad, [5] * 4, 5), grad.sum(axis=0))


def test_what_stands_behind_a_text_does_not_count():
    grad = rng.normal(size=(2, 4, 3))
    grad[0, 1:] = np.nan
    result = table_gradient(grad, [1, 3], 4)
    np.testing.assert_allclose(result[0], grad[0, 0] + grad[1, 0])
    np.testing.assert_allclose(result[1:3], grad[1, 1:3])
    np.testing.assert_array_equal(result[3], 0)


def test_rows_that_no_text_reaches_get_no_gradient():
    result = table_gradient(np.ones((2, 3, 1)), [3, 2], 6)
    assert result.ravel().tolist() == [2, 2, 1, 0, 0, 0]


def test_the_gradient_is_that_of_the_table_inside_of_a_loss():
    # The loss is a sum of the used vectors, each times fixed numbers
    fixed, lengths = rng.normal(size=(3, 6, 3)), [6, 2, 4]

    def loss(table):
        return sum(
            (place_vectors(table, 0, n) * f[:n]).sum() for f, n in zip(fixed, lengths)
        )

    want = np.empty_like(TABLE)
    for i in np.ndindex(*TABLE.shape):
        step = np.zeros_like(TABLE)
        step[i] = 1e-5
        want[i] = (loss(TABLE + step) - loss(TABLE - step)) / 2e-5
    np.testing.assert_allclose(table_gradient(fixed, lengths, 8), want, atol=1e-8)


def test_a_text_without_words_changes_nothing():
    grad = rng.normal(size=(2, 3, 2))
    np.testing.assert_allclose(table_gradient(grad, [0, 3], 3), grad[1])
