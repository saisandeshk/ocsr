import numpy as np

from _load import load_solution

mod = load_solution(__file__)
stack, merge, conv2d_single_filter = mod.stack, mod.merge, mod.conv2d_single_filter


def test_two_filters_by_hand():
    got = merge([np.array([[1.0, 2.0]]), np.array([[10.0, 0.0, -1.0]])])
    assert np.allclose(got, [[10, 20, -1, -2]])
    assert np.allclose(
        merge([np.array([[1.0, 2.0]]), np.array([[3.0], [5.0]])]), [[3, 6], [5, 10]]
    )


def test_one_filter_stays_as_it_is():
    kernel = np.arange(6.0).reshape(2, 3)
    assert np.array_equal(merge([kernel]), kernel)


def test_the_merged_filter_does_the_same():
    rng = np.random.default_rng(1)
    image = rng.normal(size=(14, 11))
    for shapes in (
        [(3, 3), (3, 3)],
        [(2, 4), (3, 1), (5, 2)],
        [(1, 1), (3, 3), (3, 3), (3, 3)],
    ):
        kernels = [rng.normal(size=s) for s in shapes]
        one = merge(kernels)
        assert one.shape == tuple(1 + sum(s[d] - 1 for s in shapes) for d in (0, 1))
        assert np.allclose(
            conv2d_single_filter(image, one), stack(image, kernels, False)
        )


def test_the_order_of_the_filters_does_not_matter():
    a, b = np.random.default_rng(2).normal(size=(2, 3, 3))
    assert np.allclose(merge([a, b]), merge([b, a]))


def test_the_relu_comes_after_every_filter():
    image, minus = np.array([[1.0, -2.0, 3.0]]), np.array([[-1.0]])
    assert np.allclose(stack(image, [minus], True), [[0, 2, 0]])
    assert np.allclose(stack(image, [minus, minus], True), [[0, 0, 0]])
    assert np.allclose(stack(image, [minus, minus], False), image)


def test_with_a_relu_no_single_filter_does_the_same():
    # A linear filter gives f(-x) = -f(x). The row with a ReLU does not.
    rng = np.random.default_rng(3)
    image, kernels = rng.normal(size=(9, 9)), list(rng.normal(size=(2, 3, 3)))
    assert np.allclose(stack(-image, kernels, False), -stack(image, kernels, False))
    assert not np.allclose(stack(-image, kernels, True), -stack(image, kernels, True))


def test_the_filters_stay_as_they_were():
    kernels, image = [np.ones((3, 3)), np.ones((3, 3))], np.ones((6, 6))
    merge(kernels), stack(image, kernels, True)
    assert all(np.all(k == 1) for k in kernels) and np.all(image == 1)
