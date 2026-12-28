import numpy as np

from _load import load_solution

mod = load_solution(__file__)
avg_pool2d, avg_pool2d_backward = mod.avg_pool2d, mod.avg_pool2d_backward


def test_the_mean_of_each_window():
    image = np.array([[[1, 5, 2, 0], [3, 4, 1, 1], [0, 0, 7, 8], [0, 2, 6, 9]]])
    assert np.allclose(avg_pool2d(image, 2), [[[3.25, 1], [0.5, 7.5]]])
    assert np.allclose(avg_pool2d(image, 2, stride=1)[0, 0], [3.25, 3, 1])


def test_what_is_left_over_is_not_used():
    image = np.zeros((1, 5, 7))
    image[:, 4], image[:, :, 6] = 100, 100
    assert avg_pool2d(image, 2).shape == (1, 2, 3) and np.all(avg_pool2d(image, 2) == 0)
    assert avg_pool2d(np.ones((2, 7, 8)), 3, stride=2).shape == (2, 3, 3)


def test_each_map_is_pooled_by_itself():
    image = np.random.default_rng(0).normal(size=(3, 6, 6))
    out = avg_pool2d(image, 3)
    for c in range(3):
        assert np.allclose(
            out[c],
            [[image[c, i : i + 3, j : j + 3].mean() for j in (0, 3)] for i in (0, 3)],
        )


def test_a_window_of_the_whole_map_gives_its_mean():
    image = np.random.default_rng(1).normal(size=(4, 5, 5))
    assert np.allclose(avg_pool2d(image, 5)[:, 0, 0], image.mean(axis=(1, 2)))


def test_every_pixel_gets_the_same_share():
    got = avg_pool2d_backward(np.array([[[4.0, 8.0]]]), (1, 3, 5), 2)
    assert np.allclose(got, [[[1, 1, 2, 2, 0], [1, 1, 2, 2, 0], [0, 0, 0, 0, 0]]])


def test_the_shares_of_overlapping_windows_add_up():
    got = avg_pool2d_backward(np.ones((1, 1, 3)), (1, 2, 4), 2, stride=1)
    assert np.allclose(got, [[[0.25, 0.5, 0.5, 0.25]] * 2])


def test_the_way_back_fits_the_way_there():
    # For a linear function, <pool(x), g> and <x, back(g)> are the same number.
    rng = np.random.default_rng(2)
    for k, s in ((2, None), (3, 2), (3, 1), (2, 3)):
        x = rng.normal(size=(2, 7, 8))
        g = rng.normal(size=avg_pool2d(x, k, s).shape)
        assert np.isclose(
            (avg_pool2d(x, k, s) * g).sum(),
            (x * avg_pool2d_backward(g, x.shape, k, s)).sum(),
        )


def test_the_image_stays_as_it_was():
    image = np.arange(16).reshape(1, 4, 4)
    before = image.copy()
    avg_pool2d(image, 2)
    assert np.array_equal(image, before)
