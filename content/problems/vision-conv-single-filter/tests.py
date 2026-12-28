import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution(__file__).conv2d_single_filter


def test_four_places_by_hand():
    image = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0], [7.0, 8.0, 9.0]])
    # Upper left: 1 * 1 + 5 * 10, and so on.
    assert conv2d_single_filter(
        image, np.array([[1.0, 0.0], [0.0, 10.0]])
    ).tolist() == [[51, 62], [84, 95]]


def test_the_filter_is_not_turned_around():
    image = np.zeros((3, 3))
    image[1, 2] = 1
    kernel = np.arange(9.0).reshape(3, 3)
    assert conv2d_single_filter(image, kernel).tolist() == [[5.0]]


def test_image_and_filter_need_not_be_square():
    rng = np.random.default_rng(0)
    image, kernel = rng.normal(size=(5, 9)), rng.normal(size=(2, 4))
    got = conv2d_single_filter(image, kernel)
    assert got.shape == (4, 6) and np.isclose(
        got[3, 5], np.sum(image[3:5, 5:9] * kernel)
    )


def test_a_filter_of_one_pixel_scales_the_image():
    image = np.arange(6.0).reshape(2, 3)
    assert np.allclose(conv2d_single_filter(image, np.array([[3.0]])), 3 * image)


def test_a_filter_as_large_as_the_image():
    image = np.arange(6.0).reshape(2, 3)
    assert conv2d_single_filter(image, np.ones((2, 3))).tolist() == [[15.0]]


def test_whole_numbers_in_the_image_and_fractions_in_the_filter():
    image = np.array([[1, 2], [3, 5]])
    assert np.allclose(conv2d_single_filter(image, np.full((2, 2), 0.25)), [[2.75]])


def test_bytes_do_not_run_over():
    image = np.full((3, 3), 200, dtype=np.uint8)
    assert np.allclose(conv2d_single_filter(image, np.ones((3, 3))), [[1800.0]])


def test_an_even_surface_has_no_edges():
    edges = np.array([[-1.0, 0.0, 1.0]] * 3)
    assert np.allclose(conv2d_single_filter(np.full((6, 6), 7.0), edges), 0)


def test_a_moved_image_gives_a_moved_result():
    rng = np.random.default_rng(1)
    image, kernel = np.zeros((9, 9)), rng.normal(size=(3, 3))
    image[2:5, 2:5] = rng.normal(size=(3, 3))
    moved = np.roll(image, (1, 2), axis=(0, 1))
    assert np.allclose(
        conv2d_single_filter(moved, kernel)[1:, 2:],
        conv2d_single_filter(image, kernel)[:-1, :-2],
    )


def test_it_agrees_with_scipy():
    # From scipy.signal.correlate2d(image, kernel, mode="valid").
    image = np.arange(20.0).reshape(4, 5) ** 2 % 7
    kernel = np.array([[1.0, -2.0, 0.5], [0.0, 3.0, 1.0]])
    assert np.allclose(
        conv2d_single_filter(image, kernel),
        [[3.0, -5.0, 8.0], [12.0, 14.5, 3.0], [14.0, 2.5, 12.0]],
    )


def test_nothing_that_was_passed_in_is_changed():
    image, kernel = np.ones((3, 3)), np.ones((2, 2))
    conv2d_single_filter(image, kernel)
    assert (image == 1).all() and (kernel == 1).all()
