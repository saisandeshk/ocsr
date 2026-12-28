import numpy as np

from _load import load_solution

depthwise_separable_conv2d = load_solution(__file__).depthwise_separable_conv2d


def some(C_in, C_out, H, W, kH, kW, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(C_in, H, W)),
        rng.normal(size=(C_in, 1, kH, kW)),
        rng.normal(size=(C_out, C_in, 1, 1)),
    )


def test_one_map_by_hand():
    x = np.array([[[1.0, 2.0], [3.0, 4.0]]])
    got = depthwise_separable_conv2d(
        x, np.ones((1, 1, 2, 2)), np.full((1, 1, 1, 1), 3.0)
    )
    assert got.tolist() == [[[30.0]]]


def test_the_shape_of_the_result():
    assert depthwise_separable_conv2d(*some(4, 7, 6, 9, 3, 2)).shape == (7, 4, 8)


def test_no_map_influences_another_in_the_first_step():
    x, depthwise, _ = some(3, 3, 5, 5, 3, 3)
    keep = np.eye(3)[:, :, None, None]  # the second step passes each map on as it is
    before = depthwise_separable_conv2d(x, depthwise, keep)
    x[1] = 99
    after = depthwise_separable_conv2d(x, depthwise, keep)
    assert np.allclose(before[[0, 2]], after[[0, 2]]) and not np.allclose(
        before[1], after[1]
    )


def test_the_second_step_mixes_the_maps():
    x, depthwise, _ = some(2, 1, 4, 4, 2, 2)
    parts = depthwise_separable_conv2d(x, depthwise, np.eye(2)[:, :, None, None])
    got = depthwise_separable_conv2d(
        x, depthwise, np.array([[2.0, -3.0]])[:, :, None, None]
    )
    assert np.allclose(got[0], 2 * parts[0] - 3 * parts[1])


def test_it_is_an_ordinary_convolution_with_special_weights():
    x, depthwise, pointwise = some(4, 5, 6, 7, 3, 2, seed=1)
    full = pointwise * depthwise[None, :, 0]  # (C_out, C_in, kH, kW)
    got = depthwise_separable_conv2d(x, depthwise, pointwise)
    for f, i, j in np.ndindex(got.shape):
        assert np.isclose(got[f, i, j], np.sum(x[:, i : i + 3, j : j + 2] * full[f]))


def test_a_filter_of_one_pixel():
    x, _, pointwise = some(3, 2, 4, 4, 1, 1)
    got = depthwise_separable_conv2d(x, np.ones((3, 1, 1, 1)), pointwise)
    assert np.allclose(got, np.einsum("fc,chw->fhw", pointwise[:, :, 0, 0], x))


def test_nothing_that_was_passed_in_is_changed():
    given = some(2, 2, 4, 4, 2, 2)
    before = [a.copy() for a in given]
    depthwise_separable_conv2d(*given)[:] = 0
    assert all(np.array_equal(a, b) for a, b in zip(given, before))
