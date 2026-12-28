import numpy as np

from _load import load_solution

conv2d_multi_filter = load_solution(__file__).conv2d_multi_filter


def slow(image, kernel):
    out, _, kH, kW = kernel.shape
    _, H, W = image.shape
    got = np.zeros((out, H - kH + 1, W - kW + 1))
    for f, i, j in np.ndindex(got.shape):
        got[f, i, j] = np.sum(image[:, i : i + kH, j : j + kW] * kernel[f])
    return got


def test_two_filters_on_one_layer():
    image = np.array([[[1.0, 2.0], [3.0, 4.0]]])
    kernel = np.array([[[[1.0, 1.0], [1.0, 1.0]]], [[[1.0, 0.0], [0.0, -1.0]]]])
    assert conv2d_multi_filter(image, kernel).tolist() == [[[10.0]], [[-3.0]]]


def test_a_map_for_each_filter():
    assert conv2d_multi_filter(np.ones((3, 6, 8)), np.ones((5, 3, 2, 4))).shape == (
        5,
        5,
        5,
    )
    assert conv2d_multi_filter(np.ones((4, 6, 8)), np.ones((1, 4, 3, 3))).shape == (
        1,
        4,
        6,
    )


def test_the_maps_come_in_the_order_of_the_filters():
    rng = np.random.default_rng(0)
    image, kernel = rng.normal(size=(2, 5, 5)), rng.normal(size=(3, 2, 3, 3))
    maps = conv2d_multi_filter(image, kernel)
    assert np.allclose(conv2d_multi_filter(image, kernel[::-1]), maps[::-1])


def test_a_filter_does_not_know_of_the_others():
    rng = np.random.default_rng(1)
    image, kernel = rng.normal(size=(2, 5, 5)), rng.normal(size=(3, 2, 3, 3))
    maps, changed = conv2d_multi_filter(image, kernel), kernel.copy()
    changed[1] *= 100
    got = conv2d_multi_filter(image, changed)
    assert np.allclose(got[[0, 2]], maps[[0, 2]]) and np.allclose(got[1], 100 * maps[1])


def test_as_many_filters_as_layers():
    # Here the first two axes of the kernel could be mixed up without an error.
    rng = np.random.default_rng(2)
    image, kernel = rng.normal(size=(3, 6, 4)), rng.normal(size=(3, 3, 2, 3))
    assert np.allclose(conv2d_multi_filter(image, kernel), slow(image, kernel))


def test_it_agrees_with_the_definition():
    rng = np.random.default_rng(3)
    image, kernel = rng.normal(size=(4, 7, 6)), rng.normal(size=(6, 4, 3, 2))
    assert np.allclose(conv2d_multi_filter(image, kernel), slow(image, kernel))


def test_nothing_that_was_passed_in_is_changed():
    image, kernel = np.ones((1, 3, 3)), np.ones((2, 1, 2, 2))
    conv2d_multi_filter(image, kernel)[:] = 0
    assert (image == 1).all() and (kernel == 1).all()
