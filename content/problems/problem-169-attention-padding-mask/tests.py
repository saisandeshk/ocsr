import warnings

import numpy as np
from solution import allowed, masked_attention

rng = np.random.default_rng(0)


def test_without_filler_only_later_words_are_hidden():
    np.testing.assert_array_equal(
        allowed(np.ones((1, 3), dtype=bool))[0], np.tril(np.ones((3, 3), dtype=bool))
    )


def test_filler_on_the_right_is_hidden_from_all_others():
    mask = allowed(np.array([[True, True, False, False]]))[0].astype(int)
    np.testing.assert_array_equal(
        mask, [[1, 0, 0, 0], [1, 1, 0, 0], [1, 1, 1, 0], [1, 1, 0, 1]]
    )


def test_filler_on_the_left_leaves_no_row_empty():
    mask = allowed(np.array([[False, False, True, True]]))[0]
    np.testing.assert_array_equal(
        mask.astype(int), [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 1]]
    )


def test_every_text_has_a_mask_of_its_own():
    real = rng.random((4, 6)) < 0.6
    masks = allowed(real)
    assert masks.shape == (4, 6, 6) and masks.dtype == bool
    for b in range(4):
        for i in range(6):
            for j in range(6):
                assert masks[b, i, j] == (i == j or (j < i and real[b, j]))


def test_each_real_token_gets_what_it_would_get_without_filler():
    T, n = 7, 4
    scores, values = rng.normal(size=(2, T, T)), rng.normal(size=(2, T, 3))
    real = np.zeros((2, T), dtype=bool)
    real[0, :n], real[1, T - n :] = True, True
    result = masked_attention(scores, values, real)
    whole = np.ones((1, n), dtype=bool)
    left, right = slice(0, n), slice(T - n, T)
    np.testing.assert_allclose(
        result[0, left],
        masked_attention(scores[:1, left, left], values[:1, left], whole)[0],
    )
    np.testing.assert_allclose(
        result[1, right],
        masked_attention(scores[1:, right, right], values[1:, right], whole)[0],
    )


def test_the_mix_of_two_words_by_hand():
    scores = np.array([[[0.0, 9.0], [np.log(3), 0.0]]])
    result = masked_attention(
        scores, np.array([[[4.0], [8.0]]]), np.ones((1, 2), dtype=bool)
    )
    np.testing.assert_allclose(result[0, :, 0], [4, 5])


def test_the_rows_of_filler_are_zero():
    real = np.array([[False, True, True, False]])
    result = masked_attention(
        rng.normal(size=(1, 4, 4)), rng.normal(size=(1, 4, 2)), real
    )
    np.testing.assert_array_equal(result[0, [0, 3]], 0)
    assert np.abs(result[0, [1, 2]]).min() > 0


def test_wild_numbers_in_the_filler_do_not_matter():
    real = np.array(
        [[False, False, True, True, True], [True, True, True, False, False]]
    )
    scores, values = rng.normal(size=(2, 5, 5)), rng.normal(size=(2, 5, 3))
    want = masked_attention(scores, values, real)
    for wild in (np.nan, np.inf, -np.inf):
        s, v = scores.copy(), values.copy()
        v[~real] = wild
        s[~real] = wild
        s.swapaxes(1, 2)[~real] = wild
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            np.testing.assert_allclose(masked_attention(s, v, real), want)


def test_large_scores_do_not_overflow():
    scores = np.array([[[0.0, 0.0], [1000.0, 0.0]]])
    result = masked_attention(
        scores, np.array([[[1.0], [2.0]]]), np.ones((1, 2), dtype=bool)
    )
    np.testing.assert_allclose(result[0, :, 0], [1, 1])


def test_scores_and_values_stay_as_they_were():
    scores, values = rng.normal(size=(1, 3, 3)), rng.normal(size=(1, 3, 2))
    before = scores.copy(), values.copy()
    masked_attention(scores, values, np.array([[False, True, True]]))
    np.testing.assert_array_equal(scores, before[0])
    np.testing.assert_array_equal(values, before[1])
