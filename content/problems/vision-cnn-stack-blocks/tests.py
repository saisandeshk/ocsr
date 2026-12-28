import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
stack_cnn_blocks, receptive_field = _module.stack_cnn_blocks, _module.receptive_field
cnn_block = load_solution("vision-cnn-one-block").cnn_block


def test_each_block_works_on_the_result_of_the_one_before():
    rng = np.random.default_rng(0)
    image = rng.normal(size=(2, 14, 12))
    first, second = rng.normal(size=(3, 2, 3, 3)), rng.normal(size=(4, 3, 3, 3))
    got = stack_cnn_blocks(image, [first, second])
    assert got.shape == (4, 2, 1)
    assert np.allclose(got, cnn_block(cnn_block(image, first, 2), second, 2))


def test_the_size_of_the_pooling_reaches_every_block():
    rng = np.random.default_rng(1)
    image = rng.normal(size=(1, 20, 20))
    kernels = [rng.normal(size=(2, 1, 3, 3)), rng.normal(size=(2, 2, 3, 3))]
    got = stack_cnn_blocks(image, kernels, pool_size=3)
    assert got.shape == (2, 1, 1)
    assert np.allclose(got, cnn_block(cnn_block(image, kernels[0], 3), kernels[1], 3))


def test_without_blocks_the_image_comes_back():
    image = np.random.default_rng(2).normal(size=(2, 3, 3))
    assert np.array_equal(stack_cnn_blocks(image, []), image)
    assert receptive_field([]) == 1


def test_the_field_by_hand():
    # One number, 2 before the pooling, 4 before the convolution, 8 before the pooling,
    # 10 before the convolution.
    assert receptive_field([3]) == 4
    assert receptive_field([3, 3]) == 10


def test_without_pooling_every_layer_adds_a_little():
    assert receptive_field([3, 3], pool_size=1) == 5
    assert receptive_field([3, 3, 3], pool_size=1) == 7
    assert receptive_field([7, 3, 5], pool_size=1) == 13


def test_the_order_of_the_sizes_counts():
    # [5, 1]: 1, 2, 2, 4, 8. And [1, 5]: 1, 2, 6, 12, 12.
    assert receptive_field([5, 1]) == 8
    assert receptive_field([1, 5]) == 12


@pytest.mark.parametrize(
    "sizes, pool",
    [([3], 2), ([3, 2], 2), ([2, 4], 2), ([2, 2, 2], 2), ([4, 2], 3), ([3, 5], 1)],
)
def test_the_field_is_the_one_you_can_measure(sizes, pool):
    # All patterns are ones and all pixels positive.
    # Then a very bright pixel is noticed wherever the number looks.
    kernels = [np.ones((1, 1, k, k)) for k in sizes]
    side = receptive_field(sizes, pool)
    image = np.ones((1, side + 3, side + 3))
    before = stack_cnn_blocks(image, kernels, pool)[0, 0, 0]
    seen = []
    for column in range(side + 3):
        bright = image.copy()
        bright[0, 0, column] = 1000.0
        seen.append(stack_cnn_blocks(bright, kernels, pool)[0, 0, 0] > before)
    assert seen == [True] * side + [False] * 3


def test_the_arrays_stay_as_they_were():
    image, kernels = np.ones((1, 8, 8)), [np.ones((1, 1, 3, 3))]
    stack_cnn_blocks(image, kernels)
    assert np.array_equal(image, np.ones((1, 8, 8)))
    assert len(kernels) == 1
