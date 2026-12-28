import numpy as np
import pytest
from solution import multi_token_loss, shifted_targets

rng = np.random.default_rng(0)


def test_the_first_layer_predicts_the_next_token():
    ids = np.array([[1, 2, 3], [4, 5, 6]])
    np.testing.assert_array_equal(
        shifted_targets(ids, 1), [[[2, 3, -100], [5, 6, -100]]]
    )


def test_each_further_layer_looks_one_place_further():
    ids = np.arange(10, 16)[None]
    targets = shifted_targets(ids, 3, ignore=-1)
    assert targets.shape == (3, 1, 6)
    np.testing.assert_array_equal(targets[2, 0], [13, 14, 15, -1, -1, -1])


def test_a_model_that_knows_nothing_pays_the_logarithm():
    ids = rng.integers(0, 6, size=(2, 5))
    assert multi_token_loss(np.ones((1, 2, 5, 6)), ids, [1.0]) == pytest.approx(
        np.log(6)
    )


def test_the_loss_of_one_layer_by_hand():
    # Two places have a target, with the probabilities 3/4 and 1/2
    logits = np.log(np.array([[[[1.0, 3.0], [1.0, 1.0], [9.0, 1.0]]]]))
    ids = np.array([[0, 1, 0]])
    assert multi_token_loss(logits, ids, [1.0]) == pytest.approx(
        -(np.log(0.75) + np.log(0.5)) / 2
    )


def test_every_layer_has_a_mean_of_its_own():
    logits, ids = rng.normal(size=(3, 4, 7, 5)), rng.integers(0, 5, size=(4, 7))
    want = 0.0
    for k, weight in enumerate([1.0, 0.5, 0.1]):
        losses = [
            np.log(np.exp(logits[k, b, t]).sum()) - logits[k, b, t, ids[b, t + k + 1]]
            for b in range(4)
            for t in range(7 - k - 1)
        ]
        want += weight * np.mean(losses)
    assert multi_token_loss(logits, ids, [1.0, 0.5, 0.1]) == pytest.approx(want)


def test_scores_at_places_without_a_target_do_not_matter():
    logits, ids = rng.normal(size=(2, 1, 5, 4)), rng.integers(0, 4, size=(1, 5))
    before = multi_token_loss(logits, ids, [1.0, 1.0])
    logits[0, 0, 4:] = 77.0 * rng.normal(size=(1, 4))
    logits[1, 0, 3:] = 77.0 * rng.normal(size=(2, 4))
    assert multi_token_loss(logits, ids, [1.0, 1.0]) == pytest.approx(before)


def test_large_scores_do_not_overflow():
    logits = np.zeros((1, 1, 3, 2))
    logits[0, 0, :, 0] = 1000.0
    assert multi_token_loss(logits, np.array([[0, 0, 1]]), [1.0]) == pytest.approx(
        500.0
    )


def test_text_and_scores_stay_as_they_were():
    logits, ids = rng.normal(size=(2, 1, 4, 3)), np.array([[0, 1, 2, 1]])
    before = logits.copy()
    multi_token_loss(logits, ids, [1.0, 1.0])
    shifted_targets(ids, 2)
    np.testing.assert_array_equal(logits, before)
    assert ids.tolist() == [[0, 1, 2, 1]]
