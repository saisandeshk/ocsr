import numpy as np
from solution import embed_batch, patch_embedding

rng = np.random.default_rng(0)
KERNEL, BIAS = rng.normal(size=(5, 3, 4, 4)), rng.normal(size=5)


def by_loops(image, kernel, bias):
    """A convolution with steps as long as the filter;
    what lies outside of the image is 0."""
    p, (_, H, W) = kernel.shape[-1], image.shape
    rows = []
    for top in range(0, H, p):
        for left in range(0, W, p):
            patch = image[:, top : top + p, left : left + p]
            _, h, w = patch.shape
            rows.append(
                [(patch * f[:, :h, :w]).sum() + b for f, b in zip(kernel, bias)]
            )
    return np.array(rows)


def test_it_is_a_convolution_with_long_steps():
    image = rng.normal(size=(3, 8, 12))
    np.testing.assert_allclose(
        patch_embedding(image, KERNEL, BIAS), by_loops(image, KERNEL, BIAS)
    )


def test_sides_that_do_not_fit_are_filled_up_at_the_end():
    for H, W in ((5, 8), (8, 9), (1, 1), (7, 13)):
        image = rng.normal(size=(3, H, W))
        tokens = patch_embedding(image, KERNEL, BIAS)
        assert tokens.shape == (-(-H // 4) * -(-W // 4), 5)
        np.testing.assert_allclose(tokens, by_loops(image, KERNEL, BIAS))


def test_every_channel_meets_its_own_weights():
    kernel = np.zeros((1, 2, 2, 2))
    kernel[0, 1, 0, 1] = 1.0
    image = np.arange(8.0).reshape(2, 2, 2)
    # The second channel is 4 5 6 7, and the filter takes its upper right pixel
    np.testing.assert_allclose(
        patch_embedding(image, kernel, np.array([10.0])), [[15.0]]
    )


def test_a_batch_is_as_long_as_its_longest_picture():
    images = [
        rng.normal(size=(3, 4, 4)),
        rng.normal(size=(3, 8, 10)),
        rng.normal(size=(3, 9, 4)),
    ]
    tokens, real = embed_batch(images, KERNEL, BIAS)
    assert tokens.shape == (3, 6, 5) and real.shape == (3, 6)
    assert real.sum(axis=1).tolist() == [1, 6, 3]
    assert real[2].tolist() == [True, True, True, False, False, False]


def test_each_picture_gets_what_it_would_get_alone():
    images = [
        rng.normal(size=(3, 6, 6)),
        rng.normal(size=(3, 4, 16)),
        rng.normal(size=(3, 3, 5)),
    ]
    tokens, real = embed_batch(images, KERNEL, BIAS)
    for i, image in enumerate(images):
        np.testing.assert_allclose(
            tokens[i][real[i]], patch_embedding(image, KERNEL, BIAS)
        )


def test_filler_is_zero_and_without_a_bias():
    tokens, real = embed_batch([np.ones((3, 4, 4)), np.ones((3, 4, 12))], KERNEL, BIAS)
    np.testing.assert_array_equal(tokens[~real], np.zeros((2, 5)))


def test_a_black_picture_is_still_a_real_one():
    tokens, real = embed_batch([np.zeros((3, 4, 8))], KERNEL, BIAS)
    assert real.all()
    np.testing.assert_allclose(tokens[0], [BIAS, BIAS])


def test_the_images_stay_as_they_were():
    image = rng.normal(size=(3, 5, 5))
    before = image.copy()
    embed_batch([image], KERNEL, BIAS)
    np.testing.assert_array_equal(image, before)
