import numpy as np

from _load import load_solution

mod = load_solution(__file__)
sobel_gradients, sobel_edges = mod.sobel_gradients, mod.sobel_edges


def test_nine_pixels_by_hand():
    img = np.array([[1.0, 2.0, 4.0], [0.0, 9.0, 5.0], [7.0, 1.0, 3.0]])
    gx, gy = sobel_gradients(img)
    assert gx.shape == gy.shape == (1, 1)
    assert gx[0, 0] == (4 - 1) + 2 * (5 - 0) + (3 - 7) and gy[0, 0] == (7 - 1) + 2 * (
        1 - 2
    ) + (3 - 4)


def test_a_ramp_has_the_same_slope_everywhere():
    r, c = np.indices((6, 9)).astype(float)
    gx, gy = sobel_gradients(3 * c - 2 * r + 100)
    assert gx.shape == (4, 7) and np.allclose(gx, 24) and np.allclose(gy, -16)


def test_an_even_picture_has_no_edges():
    strength, _ = sobel_edges(np.full((5, 5), 200, dtype=np.uint8))
    assert np.all(strength == 0)


def test_the_strength_joins_both_directions():
    r, c = np.indices((5, 5)).astype(float)
    strength, direction = sobel_edges(3 * c + 4 * r)
    assert np.allclose(strength, 40) and np.allclose(
        direction, np.degrees(np.arctan2(4, 3))
    )


def test_the_direction_goes_all_the_way_round():
    r, c = np.indices((3, 3)).astype(float)
    for degrees in (0, 45, 90, 135, 170, -170, -135, -90, -30):
        a = np.radians(degrees)
        _, direction = sobel_edges(np.cos(a) * c + np.sin(a) * r)
        assert np.isclose(direction[0, 0], degrees)


def test_dark_and_bright_whole_numbers():
    img = np.array([[250, 250, 0, 0]] * 3, dtype=np.uint8)
    gx, gy = sobel_gradients(img)
    assert np.allclose(gx, [[-1000, -1000]]) and np.allclose(gy, 0)


def test_turning_the_picture_swaps_the_directions():
    img = np.random.default_rng(0).normal(size=(7, 6))
    gx, gy = sobel_gradients(img)
    tx, ty = sobel_gradients(img.T)
    assert np.allclose(tx, gy.T) and np.allclose(ty, gx.T)
