import numpy as np

from _load import load_solution

mod = load_solution(__file__)
batch_norm2d, fold, conv2d_multi_filter = (
    mod.batch_norm2d,
    mod.fold,
    mod.conv2d_multi_filter,
)


def test_each_map_has_mean_zero_and_variance_one():
    x = np.random.default_rng(0).normal(3, 5, size=(4, 3, 6, 5))
    out = batch_norm2d(x, np.ones(3), np.zeros(3))
    assert out.shape == x.shape
    assert np.allclose(out.mean(axis=(0, 2, 3)), 0) and np.allclose(
        out.var(axis=(0, 2, 3)), 1, atol=1e-5
    )


def test_all_places_and_pictures_share_one_mean():
    x = np.array([[[[0.0, 2.0]]], [[[4.0, 6.0]]]])
    # The mean is 3 and the variance (9 + 1 + 1 + 9) / 4 = 5.
    assert np.allclose(
        batch_norm2d(x, np.array([1.0]), np.array([0.0]), eps=0) * np.sqrt(5), x - 3
    )


def test_scale_and_shift_belong_to_the_maps():
    x = np.random.default_rng(1).normal(size=(2, 3, 3, 3))
    plain, gamma, beta = (
        batch_norm2d(x, np.ones(3), np.zeros(3)),
        np.array([1.0, 2.0, 0.0]),
        np.array([0.0, -1.0, 7.0]),
    )
    out = batch_norm2d(x, gamma, beta)
    for c in range(3):
        assert np.allclose(out[:, c], gamma[c] * plain[:, c] + beta[c])


def test_moving_the_picture_moves_the_result():
    x = np.random.default_rng(2).normal(size=(3, 2, 4, 6))
    out = batch_norm2d(x, np.ones(2), np.zeros(2))
    assert np.allclose(
        batch_norm2d(np.roll(x, 2, axis=3), np.ones(2), np.zeros(2)),
        np.roll(out, 2, axis=3),
    )


def test_an_even_map_gives_the_shift():
    out = batch_norm2d(np.full((2, 1, 3, 3), 8.0), np.array([5.0]), np.array([0.5]))
    assert np.allclose(out, 0.5)


def test_one_convolution_does_the_work_of_both():
    rng = np.random.default_rng(3)
    for eps in (1e-5, 0.3):
        image, kernel, bias = (
            rng.normal(size=(2, 7, 5)),
            rng.normal(size=(3, 2, 3, 2)),
            rng.normal(size=3),
        )
        gamma, beta, mean = rng.normal(size=(3, 3))
        var = rng.uniform(0.01, 4, size=3)
        want = conv2d_multi_filter(image, kernel) + bias[:, None, None]
        want = (
            gamma[:, None, None]
            * (want - mean[:, None, None])
            / np.sqrt(var + eps)[:, None, None]
            + beta[:, None, None]
        )
        new_kernel, new_bias = fold(kernel, bias, gamma, beta, mean, var, eps)
        assert new_kernel.shape == kernel.shape and new_bias.shape == (3,)
        assert np.allclose(
            conv2d_multi_filter(image, new_kernel) + new_bias[:, None, None], want
        )


def test_a_bias_before_the_layer_drops_out():
    x = np.random.default_rng(4).normal(size=(3, 2, 4, 4))
    moved = x + np.array([10.0, -3.0])[:, None, None]
    gamma, beta = np.array([2.0, 1.0]), np.array([0.0, 1.0])
    assert np.allclose(batch_norm2d(moved, gamma, beta), batch_norm2d(x, gamma, beta))


def test_weights_and_pictures_stay_as_they_were():
    x, kernel, bias = np.ones((1, 2, 2, 2)), np.ones((2, 1, 1, 1)), np.ones(2)
    batch_norm2d(x, np.full(2, 3.0), np.ones(2))
    fold(kernel, bias, np.full(2, 3.0), np.ones(2), np.zeros(2), np.ones(2))
    assert np.all(x == 1) and np.all(kernel == 1) and np.all(bias == 1)
