import numpy as np

from _load import load_solution

residual_block = load_solution(__file__).residual_block


def some(C, H, W, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(C, H, W)), rng.normal(size=(C, C, 3, 3)) * 0.3


def test_with_weights_of_0_only_the_relu_is_left():
    x, _ = some(3, 4, 5)
    assert np.allclose(residual_block(x, np.zeros((3, 3, 3, 3))), np.maximum(x, 0))


def test_the_shape_stays():
    for shape in ((1, 1, 1), (2, 3, 7), (5, 4, 4)):
        assert residual_block(*some(*shape)).shape == shape


def test_a_change_is_added_to_the_input():
    x, kernel = np.array([[[1.0, 2.0], [3.0, 4.0]]]), np.zeros((1, 1, 3, 3))
    kernel[0, 0, 1, 2] = (
        10  # the neighbor on the right, and a 0 from the frame at the edge
    )
    assert residual_block(x, kernel).tolist() == [[[21, 2], [43, 4]]]


def test_the_relu_comes_after_the_plus():
    x, kernel = np.full((1, 1, 1), 5.0), np.zeros((1, 1, 3, 3))
    kernel[
        0, 0, 1, 1
    ] = -0.8  # the convolution alone gives -4, and a ReLU before the plus would drop it
    assert np.allclose(residual_block(x, kernel), 1.0)
    kernel[0, 0, 1, 1] = -2
    assert np.allclose(residual_block(x, kernel), 0.0)


def test_the_maps_are_mixed_by_the_convolution():
    x, kernel = np.zeros((2, 3, 3)), np.zeros((2, 2, 3, 3))
    x[0] = 1
    kernel[1, 0, 1, 1] = 7
    got = residual_block(x, kernel)
    assert (got[0] == 1).all() and (got[1] == 7).all()


def test_every_place_agrees_with_the_definition():
    x, kernel = some(3, 4, 5, seed=1)
    framed = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    got = residual_block(x, kernel)
    for c, i, j in np.ndindex(got.shape):
        change = np.sum(framed[:, i : i + 3, j : j + 3] * kernel[c])
        assert np.isclose(got[c, i, j], max(x[c, i, j] + change, 0))


def test_nothing_that_was_passed_in_is_changed():
    x, kernel = some(2, 3, 3)
    before = x.copy(), kernel.copy()
    residual_block(x, kernel)[:] = 0
    assert np.array_equal(x, before[0]) and np.array_equal(kernel, before[1])
