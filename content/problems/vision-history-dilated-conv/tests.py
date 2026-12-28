import numpy as np

from _load import load_solution

mod = load_solution(__file__)
dilated_conv2d, receptive_field = mod.dilated_conv2d, mod.receptive_field


def test_the_pixels_lie_apart():
    image = np.arange(9.0).reshape(3, 3)
    assert np.allclose(
        dilated_conv2d(image, np.array([[1.0, 10.0], [100.0, 1000.0]]), 2),
        [[0 + 20 + 600 + 8000]],
    )


def test_without_gaps_it_is_the_ordinary_convolution():
    rng = np.random.default_rng(0)
    image, kernel = rng.normal(size=(6, 7)), rng.normal(size=(3, 2))
    want = [
        [(image[i : i + 3, j : j + 2] * kernel).sum() for j in range(6)]
        for i in range(4)
    ]
    assert np.allclose(dilated_conv2d(image, kernel), want)


def test_a_filter_full_of_zeros_between_does_the_same():
    rng = np.random.default_rng(1)
    image, kernel = rng.normal(size=(12, 11)), rng.normal(size=(3, 4))
    for r in (2, 3):
        wide = np.zeros((2 * r + 1, 3 * r + 1))
        wide[::r, ::r] = kernel
        got = dilated_conv2d(image, kernel, r)
        assert got.shape == (12 - 2 * r, 11 - 3 * r) and np.allclose(
            got, dilated_conv2d(image, wide, 1)
        )


def test_the_size_of_the_view():
    assert receptive_field([], [], []) == 1 and receptive_field([7], [2], [1]) == 7
    assert receptive_field([3, 3, 3], [1, 1, 1], [1, 1, 1]) == 7
    assert receptive_field([3, 3, 3], [1, 1, 1], [1, 2, 4]) == 15
    assert receptive_field([3], [1], [6]) == 13


def test_a_stride_makes_later_layers_reach_further():
    assert receptive_field([3, 3], [2, 1], [1, 1]) == 1 + 2 + 4
    assert receptive_field([7, 3, 3], [2, 2, 1], [1, 1, 3]) == 1 + 6 + 2 * 2 + 4 * 6
    # The stride of the last layer changes nothing.
    assert receptive_field([3, 3], [1, 5], [1, 1]) == 5


def test_the_view_agrees_with_what_reaches_the_result():
    rng = np.random.default_rng(2)
    for dilations in ([1, 2], [3, 1, 2]):
        kernels = [np.abs(rng.normal(size=(1, 3))) for _ in dilations]
        field = receptive_field([3] * len(dilations), [1] * len(dilations), dilations)
        used = []
        for place in range(field):
            x = np.zeros((1, field))
            x[0, place] = 1
            for kernel, r in zip(kernels, dilations):
                x = dilated_conv2d(x, kernel, r)
            assert x.shape == (1, 1)
            used.append(x[0, 0] > 0)
        assert used[0] and used[-1]


def test_nothing_that_is_passed_in_changes():
    image, kernel = np.ones((5, 5)), np.ones((2, 2))
    dilated_conv2d(image, kernel, 3)
    assert np.all(image == 1) and np.all(kernel == 1)
