import numpy as np
import pytest
from _load import load_solution

conv2d_multi_channel = load_solution(__file__).conv2d_multi_channel


def slow(image, kernel):
    C, kH, kW = kernel.shape
    _, H, W = image.shape
    return np.array(
        [
            [
                np.sum(image[:, i : i + kH, j : j + kW] * kernel)
                for j in range(W - kW + 1)
            ]
            for i in range(H - kH + 1)
        ]
    )


def test_two_layers_by_hand():
    image = np.array([[[1.0, 2.0], [3.0, 4.0]], [[10.0, 20.0], [30.0, 40.0]]])
    kernel = np.array([[[1.0, 0.0], [0.0, 1.0]], [[0.0, 1.0], [0.0, 0.0]]])
    # 1 + 4 from the first layer, 20 from the second.
    assert conv2d_multi_channel(image, kernel).tolist() == [[25.0]]


def test_the_result_has_no_axis_for_the_layers():
    assert conv2d_multi_channel(np.ones((3, 6, 7)), np.ones((3, 3, 2))).shape == (4, 6)
    assert conv2d_multi_channel(np.ones((1, 6, 7)), np.ones((1, 3, 2))).shape == (4, 6)


def test_a_layer_with_weights_of_0_does_not_count():
    image = np.random.default_rng(0).normal(size=(3, 5, 5))
    kernel = np.random.default_rng(1).normal(size=(3, 2, 2))
    kernel[1] = 0
    other = image.copy()
    other[1] = 999
    assert np.allclose(
        conv2d_multi_channel(image, kernel), conv2d_multi_channel(other, kernel)
    )


def test_each_layer_has_weights_of_its_own():
    image = np.zeros((2, 3, 3))
    image[1, 1, 1] = 1
    kernel = np.stack([np.zeros((3, 3)), np.arange(9.0).reshape(3, 3)])
    assert conv2d_multi_channel(image, kernel).tolist() == [[4.0]]
    assert conv2d_multi_channel(image[::-1], kernel).tolist() == [[0.0]]


def test_it_agrees_with_one_window_over_all_layers():
    rng = np.random.default_rng(2)
    for C in (1, 3, 8):
        image, kernel = rng.normal(size=(C, 6, 5)), rng.normal(size=(C, 3, 2))
        assert np.allclose(conv2d_multi_channel(image, kernel), slow(image, kernel))


def test_different_numbers_of_layers():
    for layers in (2, 4):
        with pytest.raises(ValueError):
            conv2d_multi_channel(np.ones((layers, 4, 4)), np.ones((3, 2, 2)))


def test_nothing_that_was_passed_in_is_changed():
    image, kernel = np.ones((2, 3, 3)), np.ones((2, 2, 2))
    conv2d_multi_channel(image, kernel)[:] = 0
    assert (image == 1).all() and (kernel == 1).all()
