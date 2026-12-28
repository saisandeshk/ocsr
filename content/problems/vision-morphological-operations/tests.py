import numpy as np

from _load import load_solution

mod = load_solution(__file__)
erode, dilate, opening, closing = mod.erode, mod.dilate, mod.opening, mod.closing


def square(size, first, last):
    mask = np.zeros((size, size), int)
    mask[first:last, first:last] = 1
    return mask


def some_mask(seed, share=0.6, shape=(12, 15)):
    return (np.random.default_rng(seed).random(shape) < share).astype(int)


def test_a_square_loses_and_gains_one_ring():
    assert np.array_equal(erode(square(9, 2, 7), 3), square(9, 3, 6))
    assert np.array_equal(dilate(square(9, 2, 7), 3), square(9, 1, 8))
    assert np.array_equal(erode(square(9, 2, 7), 5), square(9, 4, 5))


def test_outside_of_the_picture_is_nothing():
    full = np.ones((5, 6), int)
    want = np.zeros((5, 6), int)
    want[1:-1, 1:-1] = 1
    assert np.array_equal(erode(full, 3), want) and np.array_equal(
        dilate(full, 3), full
    )


def test_both_agree_with_a_loop_over_all_pixels():
    mask = some_mask(0)
    padded = np.pad(mask, 2)
    for i, j in np.ndindex(mask.shape):
        window = padded[i : i + 5, j : j + 5]
        assert (
            erode(mask, 5)[i, j] == window.all()
            and dilate(mask, 5)[i, j] == window.any()
        )


def test_the_opening_is_the_union_of_all_squares_that_fit():
    for seed, k in ((1, 3), (2, 3), (3, 5)):
        mask = some_mask(seed, 0.9)
        want = np.zeros_like(mask)
        for i, j in np.ndindex(mask.shape[0] - k + 1, mask.shape[1] - k + 1):
            if mask[i : i + k, j : j + k].all():
                want[i : i + k, j : j + k] = 1
        assert np.array_equal(opening(mask, k), want)
        assert np.array_equal(opening(want, k), want)


def test_a_hole_is_filled_and_the_size_stays():
    mask = square(9, 2, 7)
    mask[4, 4] = 0
    assert np.array_equal(closing(mask, 3), square(9, 2, 7))


def test_the_closing_removes_nothing_at_the_border():
    full = np.ones((4, 5), int)
    assert np.array_equal(closing(full, 3), full) and np.array_equal(
        closing(full, 5), full
    )
    corner = np.zeros((6, 6), int)
    corner[0, 0] = 1
    assert np.array_equal(closing(corner, 3), corner)


def test_the_closing_is_the_opening_of_the_background():
    for seed in range(3):
        mask = some_mask(seed, 0.3)
        background = 1 - np.pad(mask, 5)
        assert np.array_equal(closing(mask, 3), 1 - opening(background, 3)[5:-5, 5:-5])


def test_small_and_large_windows():
    mask = some_mask(4)
    for f in (erode, dilate, opening, closing):
        assert np.array_equal(f(mask, 1), mask)
    assert not erode(mask, 31).any() and dilate(mask, 31).all()


def test_type_and_shape_stay_and_the_mask_too():
    mask = some_mask(5).astype(np.uint8)
    before = mask.copy()
    for f in (erode, dilate, opening, closing):
        assert f(mask, 3).dtype == np.uint8 and f(mask, 3).shape == mask.shape
    assert np.array_equal(mask, before)
