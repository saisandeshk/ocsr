import numpy as np

from _load import load_solution

mod = load_solution(__file__)
pointwise_conv = mod.pointwise_conv


def test_one_pixel_is_a_matrix_times_a_vector():
    kernel = np.array([[1.0, 2.0, 3.0], [0.0, -1.0, 1.0]])[:, :, None, None]
    got = pointwise_conv(np.array([1.0, 10.0, 100.0])[:, None, None], kernel)
    assert got.shape == (2, 1, 1) and np.allclose(got[:, 0, 0], [321, 90])


def test_every_pixel_is_treated_alike_and_alone():
    rng = np.random.default_rng(0)
    x, kernel = rng.normal(size=(3, 4, 5)), rng.normal(size=(6, 3, 1, 1))
    got = pointwise_conv(x, kernel)
    assert got.shape == (6, 4, 5)
    for i in range(4):
        for j in range(5):
            assert np.allclose(got[:, i, j], kernel[:, :, 0, 0] @ x[:, i, j])


def test_a_change_at_one_pixel_stays_there():
    rng = np.random.default_rng(1)
    x, kernel = rng.normal(size=(2, 5, 3)), rng.normal(size=(4, 2, 1, 1))
    changed = x.copy()
    changed[:, 3, 1] += 1
    moved = np.any(pointwise_conv(changed, kernel) != pointwise_conv(x, kernel), axis=0)
    assert np.argwhere(moved).tolist() == [[3, 1]]


def test_filters_can_pick_and_swap_maps():
    x = np.random.default_rng(2).normal(size=(3, 2, 7))
    swap = np.eye(3)[[2, 0]][:, :, None, None]
    assert np.allclose(pointwise_conv(x, swap), x[[2, 0]])


def test_two_in_a_row_are_one():
    rng = np.random.default_rng(3)
    x, first, second = (
        rng.normal(size=(4, 3, 3)),
        rng.normal(size=(5, 4, 1, 1)),
        rng.normal(size=(2, 5, 1, 1)),
    )
    both = (second[:, :, 0, 0] @ first[:, :, 0, 0])[:, :, None, None]
    assert np.allclose(
        pointwise_conv(pointwise_conv(x, first), second), pointwise_conv(x, both)
    )


def test_a_large_picture_is_no_problem():
    x, kernel = np.ones((8, 600, 400)), np.full((4, 8, 1, 1), 0.5)
    got = pointwise_conv(x, kernel)
    assert got.shape == (4, 600, 400) and np.all(got == 4) and np.all(x == 1)
