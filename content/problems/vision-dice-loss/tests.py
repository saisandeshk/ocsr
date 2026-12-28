import numpy as np

from _load import load_solution

mod = load_solution(__file__)
dice_coefficient, dice_loss, dice_loss_grad = (
    mod.dice_coefficient,
    mod.dice_loss,
    mod.dice_loss_grad,
)


def some_pair(seed, shape):
    rng = np.random.default_rng(seed)
    return rng.random(shape), (rng.random(shape) < 0.3).astype(float)


def test_three_pictures_by_hand():
    target = np.array([[[1.0, 1], [0, 0]]] * 3)
    pred = np.array([[[1.0, 1], [0, 0]], [[0, 0], [1, 1]], [[0.5, 0], [0.5, 0]]])
    got = dice_coefficient(pred, target)
    assert got.shape == (3,) and np.allclose(got, [1, 0, 2 * 0.5 / (1 + 2)], atol=1e-5)


def test_an_empty_picture_with_an_empty_prediction_is_right():
    nothing = np.zeros((2, 4, 4))
    assert (
        np.allclose(dice_coefficient(nothing, nothing), 1)
        and dice_loss(nothing, nothing) == 0
    )


def test_eps_stands_above_and_below():
    pred, target = np.array([[[0.5, 0.0]]]), np.array([[[1.0, 1.0]]])
    assert np.allclose(dice_coefficient(pred, target, eps=1.0), 2 / 3.5)


def test_each_picture_counts_the_same():
    target = np.zeros((2, 8, 8))
    target[0], target[1, 0, 0] = 1, 1
    pred = np.stack([np.ones((8, 8)), np.zeros((8, 8))])
    loss = dice_loss(pred, target)
    assert isinstance(loss, float) and np.isclose(loss, 0.5, atol=1e-5)


def test_more_background_changes_nothing():
    pred, target = some_pair(0, (3, 5, 6))
    wide = lambda x: np.pad(x, ((0, 0), (20, 20), (20, 20)))
    assert np.allclose(
        dice_coefficient(wide(pred), wide(target)), dice_coefficient(pred, target)
    )


def test_for_masks_it_follows_from_the_iou():
    a, b = some_pair(1, (4, 6, 6))
    a = (a < 0.4).astype(float)
    iou = np.minimum(a, b).sum(axis=(1, 2)) / np.maximum(a, b).sum(axis=(1, 2))
    assert np.allclose(dice_coefficient(a, b), 2 * iou / (1 + iou), atol=1e-5)


def test_the_gradient_agrees_with_small_steps():
    for shape, eps in (((2, 3, 4), 1e-6), ((3, 5), 0.7)):
        pred, target = some_pair(2, shape)
        grad = dice_loss_grad(pred, target, eps)
        assert grad.shape == shape
        for i in np.ndindex(shape):
            h = np.zeros(shape)
            h[i] = 1e-5
            want = (
                dice_loss(pred + h, target, eps) - dice_loss(pred - h, target, eps)
            ) / 2e-5
            assert np.isclose(grad[i], want, atol=1e-7)


def test_a_small_object_is_found_from_almost_nothing():
    target = np.zeros((1, 30, 30))
    target[0, 4:6, 7:9] = 1
    scores = np.full((1, 30, 30), -3.0)
    for _ in range(300):
        p = 1 / (1 + np.exp(-scores))
        scores = scores - 20 * dice_loss_grad(p, target) * p * (1 - p)
    assert np.array_equal(scores > 0, target == 1)
