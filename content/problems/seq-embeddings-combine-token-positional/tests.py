import numpy as np
import pytest
from solution import combine_embeddings, summary

rng = np.random.default_rng(0)


def test_every_word_gets_the_vector_of_its_place():
    words, places = (
        np.array([[1.0, 2.0], [3.0, 4.0]]),
        np.array([[10.0, 0.0], [0.0, 10.0]]),
    )
    np.testing.assert_allclose(combine_embeddings(words, places), [[11, 2], [3, 14]])


def test_all_texts_of_a_batch_get_the_same_places():
    words, places = rng.normal(size=(3, 5, 4)), rng.normal(size=(5, 4))
    result = combine_embeddings(words, places)
    assert result.shape == (3, 5, 4)
    for b in range(3):
        np.testing.assert_allclose(result[b], words[b] + places)


def test_another_number_of_places_is_an_error():
    words = np.zeros((2, 5, 4))
    for places in (1, 4, 6):
        with pytest.raises(ValueError):
            combine_embeddings(words, np.zeros((places, 4)))


def test_the_batch_is_not_taken_for_the_text():
    # Five texts with two words each, and two places
    assert combine_embeddings(np.zeros((5, 2, 3)), np.ones((2, 3))).shape == (5, 2, 3)
    with pytest.raises(ValueError):
        combine_embeddings(np.zeros((2, 5, 3)), np.ones((2, 3)))


def test_the_summary_agrees_with_the_formula():
    x = rng.normal(size=(4, 3))
    y = []
    for t in range(4):
        w = np.exp([x[t] @ x[s] / np.sqrt(3) for s in range(4)])
        y.append(sum(w[s] / w.sum() * x[s] for s in range(4)))
    np.testing.assert_allclose(summary(x), np.mean(y, axis=0))


def test_the_summary_does_not_see_the_order():
    x = rng.normal(size=(6, 4))
    np.testing.assert_allclose(summary(x[[3, 0, 5, 1, 4, 2]]), summary(x))


def test_with_places_the_order_counts():
    x, places = rng.normal(size=(6, 4)), rng.normal(size=(6, 4))
    one, other = (summary(combine_embeddings(w, places)) for w in (x, x[::-1]))
    assert np.abs(one - other).max() > 1e-3


def test_large_scores_do_not_overflow():
    x = np.array([[40.0, 0.0], [0.0, 30.0]])
    np.testing.assert_allclose(summary(x), [20, 15])


def test_the_vectors_are_not_changed():
    words, places = rng.normal(size=(2, 3)), rng.normal(size=(2, 3))
    before = words.copy(), places.copy()
    summary(combine_embeddings(words, places))
    np.testing.assert_array_equal(words, before[0])
    np.testing.assert_array_equal(places, before[1])
