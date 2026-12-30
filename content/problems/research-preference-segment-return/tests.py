import warnings

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
loss_and_slope, learn = mod.loss_and_slope, mod.learn


def test_without_weights_it_is_a_coin():
    rng = np.random.default_rng(1)
    A, B = rng.normal(size=(2, 6, 4, 3))
    for y in (np.ones(6), np.zeros(6), np.full(6, 0.5)):
        assert loss_and_slope(np.zeros(3), A, B, y)[0] == pytest.approx(np.log(2))


def test_the_sums_of_the_clips_are_compared():
    # One pair: the sums are 1 + 2 = 3 and 0 + 1 = 1.
    A, B = np.array([[[1.0], [2.0]]]), np.array([[[0.0], [1.0]]])
    p = 1 / (1 + np.exp(-2 * 0.7))
    loss, slope = loss_and_slope(np.array([0.7]), A, B, np.array([1.0]))
    assert loss == pytest.approx(-np.log(p)) and slope == pytest.approx([(p - 1) * 2])
    loss, slope = loss_and_slope(np.array([0.7]), A, B, np.array([0.5]))
    assert loss == pytest.approx(
        -0.5 * np.log(p) - 0.5 * np.log(1 - p)
    ) and slope == pytest.approx([(p - 0.5) * 2])


def test_the_slope_is_that_of_the_loss():
    rng = np.random.default_rng(2)
    A, B, w, y = (
        rng.normal(size=(5, 7, 4)),
        rng.normal(size=(5, 7, 4)),
        rng.normal(size=4),
        np.array([1, 0, 0.5, 1, 0]),
    )
    slope = loss_and_slope(w, A, B, y)[1]
    for k in range(4):
        e = 1e-6 * np.eye(4)[k]
        assert slope[k] == pytest.approx(
            (loss_and_slope(w + e, A, B, y)[0] - loss_and_slope(w - e, A, B, y)[0])
            / 2e-6,
            abs=1e-6,
        )


def test_the_order_of_the_steps_does_not_matter():
    rng = np.random.default_rng(3)
    A, B, y = (
        rng.normal(size=(3, 6, 2)),
        rng.normal(size=(3, 6, 2)),
        np.array([1.0, 0.0, 1.0]),
    )
    w = np.array([0.3, -0.8])
    assert loss_and_slope(w, A[:, ::-1], B, y)[0] == pytest.approx(
        loss_and_slope(w, A, B, y)[0]
    )


def test_large_differences_do_not_break_it():
    A, B = np.full((1, 10, 1), 200.0), np.zeros((1, 10, 1))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        right = loss_and_slope(np.array([1.0]), A, B, np.array([1.0]))
        wrong = loss_and_slope(np.array([1.0]), A, B, np.array([0.0]))
    assert (
        right[0] == pytest.approx(0)
        and right[1] == pytest.approx([0])
        and wrong[0] == pytest.approx(2000)
        and wrong[1] == pytest.approx([2000])
    )


def test_one_step_by_hand():
    # The sums differ by (2, -4). At the start p is 0.5, so the slope is -0.5 times that.
    A, B = np.array([[[1.0, 0.0], [2.0, 1.0]]]), np.array([[[1.0, 2.0], [0.0, 3.0]]])
    y = np.array([1.0])
    np.testing.assert_allclose(learn(A, B, y, steps=1, lr=0.1), [0.1, -0.2])
    np.testing.assert_allclose(learn(A, B, y, steps=0, lr=0.1), [0, 0])


def test_the_hidden_reward_is_found():
    rng = np.random.default_rng(4)
    hidden = np.array([1.5, 0.0, -1.0, 0.5])
    A, B = rng.normal(size=(2, 4000, 5, 4)) * 0.6
    y = (rng.random(4000) < 1 / (1 + np.exp(-(A - B).sum(axis=1) @ hidden))).astype(
        float
    )
    assert learn(A, B, y, 600, 0.6) == pytest.approx(hidden, abs=0.2)


def test_a_constant_for_every_step_cannot_be_seen():
    rng = np.random.default_rng(5)
    A, B, y = (
        rng.normal(size=(20, 5, 2)),
        rng.normal(size=(20, 5, 2)),
        rng.integers(0, 2, 20).astype(float),
    )
    ones = np.ones((20, 5, 1))
    w = learn(
        np.concatenate([A, ones], axis=2), np.concatenate([B, ones], axis=2), y, 50, 0.3
    )
    assert w[2] == 0 and w[:2] == pytest.approx(learn(A, B, y, 50, 0.3))
