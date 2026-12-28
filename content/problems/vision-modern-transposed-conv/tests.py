import numpy as np

from _load import load_solution

mod = load_solution(__file__)
conv_transpose2d, coverage = mod.conv_transpose2d, mod.coverage


def conv(image, kernel, stride):
    """An ordinary convolution without a frame."""
    kH, kW = kernel.shape
    rows, columns = (
        range(0, image.shape[0] - kH + 1, stride),
        range(0, image.shape[1] - kW + 1, stride),
    )
    return np.array(
        [
            [(image[i : i + kH, j : j + kW] * kernel).sum() for j in columns]
            for i in rows
        ]
    )


def test_one_number_paints_the_filter():
    kernel = np.array([[1.0, 2.0], [3.0, 4.0]])
    assert np.allclose(conv_transpose2d(np.array([[5.0]]), kernel, 3), 5 * kernel)
    x = np.zeros((3, 3))
    x[1, 2] = 2
    want = np.zeros((6, 6))
    want[2:4, 4:6] = 2 * kernel
    assert np.allclose(conv_transpose2d(x, kernel, 2), want)


def test_patches_that_overlap_are_added():
    got = conv_transpose2d(
        np.array([[1.0, 10.0, 100.0]]), np.array([[1.0, 2.0, 3.0]]), 1
    )
    assert np.allclose(got, [[1, 12, 123, 230, 300]])


def test_a_large_stride_leaves_gaps():
    got = conv_transpose2d(np.array([[1.0, 2.0]]), np.array([[1.0, 1.0]]), 4)
    assert np.allclose(got, [[1, 1, 0, 0, 2, 2]])


def test_the_size_of_the_result():
    for H, W, kH, kW, s in ((3, 5, 2, 4, 1), (4, 2, 3, 3, 2), (1, 6, 5, 1, 3)):
        got = conv_transpose2d(np.ones((H, W)), np.ones((kH, kW)), s)
        assert got.shape == ((H - 1) * s + kH, (W - 1) * s + kW)


def test_it_is_the_transpose_of_the_convolution():
    rng = np.random.default_rng(0)
    for s in (1, 2, 3):
        kernel, v = rng.normal(size=(3, 2)), rng.normal(size=(4, 3))
        u = rng.normal(size=(3 * s + 3, 2 * s + 2))
        assert conv(u, kernel, s).shape == v.shape
        assert np.isclose(
            (conv(u, kernel, s) * v).sum(), (u * conv_transpose2d(v, kernel, s)).sum()
        )


def test_how_often_each_place_is_covered():
    assert list(coverage(3, 3, 2)) == [1, 1, 2, 1, 2, 1, 1]
    assert list(coverage(4, 4, 2)) == [1, 1, 2, 2, 2, 2, 2, 2, 1, 1]
    assert list(coverage(2, 1, 3)) == [1, 0, 0, 1]


def test_the_inner_places_are_even_if_the_stride_divides_the_filter():
    for k, s in ((2, 2), (6, 2), (6, 3), (5, 1)):
        inner = list(coverage(12, k, s))[k:-k]
        assert set(inner) == {k // s}
    assert len(set(list(coverage(12, 5, 2))[5:-5])) == 2


def test_the_map_stays_as_it_was():
    x, kernel = np.ones((2, 2)), np.ones((2, 2))
    conv_transpose2d(x, kernel, 1)
    assert np.all(x == 1) and np.all(kernel == 1)
