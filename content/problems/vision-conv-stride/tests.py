import numpy as np

from _load import load_solution

conv2d_with_stride = load_solution(__file__).conv2d_with_stride


def every_place(image, kernel):
    kH, kW = kernel.shape
    rows, columns = image.shape[0] - kH + 1, image.shape[1] - kW + 1
    return np.array(
        [
            [np.sum(image[i : i + kH, j : j + kW] * kernel) for j in range(columns)]
            for i in range(rows)
        ]
    )


def test_tiles_that_do_not_overlap():
    got = conv2d_with_stride(np.arange(16.0).reshape(4, 4), np.ones((2, 2)), stride=2)
    assert got.tolist() == [[10, 18], [42, 50]]


def test_steps_of_one_are_the_ordinary_convolution():
    rng = np.random.default_rng(0)
    image, kernel = rng.normal(size=(5, 6)), rng.normal(size=(3, 2))
    assert np.allclose(conv2d_with_stride(image, kernel), every_place(image, kernel))


def test_every_second_and_every_third_place():
    rng = np.random.default_rng(1)
    image, kernel = rng.normal(size=(9, 11)), rng.normal(size=(3, 3))
    for stride in (2, 3, 4):
        assert np.allclose(
            conv2d_with_stride(image, kernel, stride),
            every_place(image, kernel)[::stride, ::stride],
        )


def test_the_size_follows_the_formula():
    for h, w, k, s, want in (
        (32, 32, 3, 2, (15, 15)),
        (7, 9, 3, 3, (2, 3)),
        (4, 5, 2, 2, (2, 2)),
        (5, 5, 5, 9, (1, 1)),
    ):
        assert conv2d_with_stride(np.zeros((h, w)), np.zeros((k, k)), s).shape == want


def test_a_step_larger_than_the_image():
    image = np.arange(12.0).reshape(3, 4)
    assert conv2d_with_stride(image, np.ones((2, 2)), stride=10).tolist() == [[10.0]]


def test_what_is_left_over_is_not_used():
    image = np.zeros((4, 5))
    image[:, 4] = 99
    assert not conv2d_with_stride(image, np.ones((2, 2)), stride=2).any()


def test_whole_numbers_and_fractions():
    assert np.allclose(
        conv2d_with_stride(np.array([[1, 2], [3, 5]]), np.full((2, 2), 0.25), 2),
        [[2.75]],
    )


def test_only_the_places_that_are_needed():
    class Watched(np.ndarray):
        cuts = 0

        def __getitem__(self, key):
            if isinstance(key, tuple) and all(isinstance(k, slice) for k in key):
                Watched.cuts += 1
            return super().__getitem__(key)

    image = np.ones((21, 21)).view(Watched)
    conv2d_with_stride(image, np.ones((3, 3)), stride=6)
    assert Watched.cuts <= 16, f"{Watched.cuts} patches for 16 places"


def test_nothing_that_was_passed_in_is_changed():
    image, kernel = np.ones((4, 4)), np.ones((2, 2))
    conv2d_with_stride(image, kernel, 2)
    assert (image == 1).all() and (kernel == 1).all()
