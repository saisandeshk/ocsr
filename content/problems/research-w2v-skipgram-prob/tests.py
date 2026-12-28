import numpy as np
import pytest
from solution import loss_and_gradients

rng = np.random.default_rng(0)
V, U = rng.normal(size=4), rng.normal(size=(7, 4))


def test_blind_guessing_costs_the_logarithm_of_the_dictionary():
    loss, _, _ = loss_and_gradients(np.zeros(3), np.ones((8, 3)), 5)
    assert loss == pytest.approx(np.log(8))


def test_the_loss_of_two_words_by_hand():
    # The scores are ln 3 and 0
    loss, _, _ = loss_and_gradients(np.array([1.0]), np.array([[np.log(3)], [0.0]]), 0)
    assert loss == pytest.approx(-np.log(0.75))


def test_the_gradient_for_the_middle_word_agrees_with_small_steps():
    _, dv, _ = loss_and_gradients(V, U, 3)
    steps = 1e-6 * np.eye(4)
    want = [
        (loss_and_gradients(V + s, U, 3)[0] - loss_and_gradients(V - s, U, 3)[0]) / 2e-6
        for s in steps
    ]
    np.testing.assert_allclose(dv, want, atol=1e-7)


def test_the_gradient_for_the_neighbors_agrees_with_small_steps():
    _, _, dU = loss_and_gradients(V, U, 3)
    want = np.empty_like(U)
    for i in np.ndindex(*U.shape):
        step = np.zeros_like(U)
        step[i] = 1e-6
        want[i] = (
            loss_and_gradients(V, U + step, 3)[0]
            - loss_and_gradients(V, U - step, 3)[0]
        ) / 2e-6
    np.testing.assert_allclose(dU, want, atol=1e-7)


def test_every_word_is_moved_and_only_one_towards_the_middle():
    _, _, dU = loss_and_gradients(V, U, 3)
    along = dU @ V
    assert along[3] < 0
    assert (np.delete(along, 3) > 0).all()


def test_pushes_and_pulls_add_up_to_nothing():
    _, _, dU = loss_and_gradients(V, U, 0)
    np.testing.assert_allclose(dU.sum(axis=0), 0, atol=1e-12)


def test_large_scores_do_not_overflow():
    loss, dv, dU = loss_and_gradients(
        np.array([1.0]), np.array([[900.0], [0.0], [-900.0]]), 2
    )
    assert loss == pytest.approx(1800)
    np.testing.assert_allclose(dv, [1800])
    np.testing.assert_allclose(dU.ravel(), [1, 0, -1], atol=1e-12)


def test_the_vectors_are_not_changed():
    v, u = V.copy(), U.copy()
    loss_and_gradients(v, u, 1)
    np.testing.assert_array_equal(v, V)
    np.testing.assert_array_equal(u, U)
