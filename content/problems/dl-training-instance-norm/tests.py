import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
instance_norm, adain = _module.instance_norm, _module.adain


def plain(x, eps=1e-5):
    """Without scale and shift."""
    return instance_norm(x, np.ones(x.shape[1]), np.zeros(x.shape[1]), eps)


def test_one_channel_by_hand():
    # Mean 2, and the squared distances 1, 1, 1, 9 have the mean 3.
    got = plain(np.array([[[[1.0, 1.0], [1.0, 5.0]]]]), eps=0.0)
    assert np.allclose(got, np.array([[[[-1, -1], [-1, 3]]]]) / np.sqrt(3))


def test_eps_stands_inside_the_root():
    assert np.allclose(plain(np.array([[[1.0, 3.0]]]), eps=3.0), [[[-0.5, 0.5]]])


def test_every_channel_of_every_image_is_on_its_own():
    x = np.random.default_rng(0).normal(3.0, 5.0, size=(2, 3, 4, 5))
    got = plain(x, eps=0.0)
    for i in range(2):
        for c in range(3):
            assert np.allclose(got[i, c], (x[i, c] - x[i, c].mean()) / x[i, c].std())


def test_one_scale_and_shift_for_each_channel():
    x = np.random.default_rng(1).normal(size=(2, 3, 4, 5))
    gamma, beta = np.array([1.0, 2.0, 3.0]), np.array([0.0, 10.0, 20.0])
    got, base = instance_norm(x, gamma, beta), plain(x)
    for c in range(3):
        assert np.allclose(got[:, c], gamma[c] * base[:, c] + beta[c])


def test_or_one_for_each_image_and_channel():
    x = np.random.default_rng(2).normal(size=(3, 3, 4, 5))
    gamma, beta = np.arange(1.0, 10.0).reshape(3, 3), np.arange(9.0).reshape(3, 3)
    got, base = instance_norm(x, gamma, beta), plain(x)
    for i in range(3):
        for c in range(3):
            assert np.allclose(got[i, c], gamma[i, c] * base[i, c] + beta[i, c])


def test_brightness_and_contrast_disappear():
    x = np.random.default_rng(3).normal(size=(1, 2, 6, 6))
    assert np.allclose(plain(7 * x + 100, eps=0.0), plain(x, eps=0.0))


@pytest.mark.parametrize("gamma, beta", [((1,), (3,)), ((3,), (1,)), ((2, 2), (2, 3))])
def test_another_number_of_channels_is_refused(gamma, beta):
    with pytest.raises(ValueError):
        instance_norm(np.ones((2, 3, 4, 4)), np.ones(gamma), np.zeros(beta))


def test_the_content_gets_the_style_of_the_same_image_and_channel():
    rng = np.random.default_rng(4)
    content = rng.normal(size=(2, 3, 4, 5))
    style = rng.normal(size=(2, 3, 7, 2)) * rng.uniform(
        1, 9, size=(2, 3, 1, 1)
    ) + rng.uniform(-9, 9, size=(2, 3, 1, 1))
    got = adain(content, style, eps=0.0)
    assert got.shape == content.shape
    assert np.allclose(got.mean(axis=(2, 3)), style.mean(axis=(2, 3)))
    assert np.allclose(got.std(axis=(2, 3)), style.std(axis=(2, 3)))
    assert np.allclose(plain(got, eps=0.0), plain(content, eps=0.0))


def test_the_own_style_changes_nothing():
    x = np.random.default_rng(5).normal(size=(2, 3, 4, 4))
    assert np.allclose(adain(x, x), x)


def test_one_axis_or_three_after_the_channels():
    x = np.random.default_rng(6).normal(size=(2, 3, 24))
    assert np.allclose(plain(x.reshape(2, 3, 2, 3, 4)).reshape(2, 3, 24), plain(x))
    assert np.allclose(adain(x, x[..., :5]).mean(axis=-1), x[..., :5].mean(axis=-1))


def test_the_arrays_stay_as_they_were():
    content, style = np.arange(4.0).reshape(1, 1, 4), np.arange(3.0).reshape(1, 1, 3)
    adain(content, style)
    assert np.array_equal(content, [[[0, 1, 2, 3]]])
    assert np.array_equal(style, [[[0, 1, 2]]])
