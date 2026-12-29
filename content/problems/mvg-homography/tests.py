import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
apply, homography = mod.apply, mod.homography

SQUARE = np.array([[0.0, 0], [1, 0], [1, 1], [0, 1]])
TRUE = np.array([[1.1, 0.12, 30], [-0.08, 0.95, 60], [1e-4, -2e-4, 1]])


def by_hand(H, x, y):
    w = H[2][0] * x + H[2][1] * y + H[2][2]
    return (H[0][0] * x + H[0][1] * y + H[0][2]) / w, (
        H[1][0] * x + H[1][1] * y + H[1][2]
    ) / w


def slowly(src, dst):
    """The method of the page, point by point."""

    def frame(points):
        mx = sum(p[0] for p in points) / len(points)
        my = sum(p[1] for p in points) / len(points)
        far = sum(math.hypot(p[0] - mx, p[1] - my) for p in points) / len(points)
        s = math.sqrt(2) / far
        return np.array([[s, 0, -s * mx], [0, s, -s * my], [0, 0, 1]])

    A, B, rows = frame(src), frame(dst), []
    for p, q in zip(src, dst):
        (x, y), (u, v) = by_hand(A, *p), by_hand(B, *q)
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    values, vectors = np.linalg.eigh(np.array(rows).T @ np.array(rows))
    H = np.linalg.inv(B) @ vectors[:, 0].reshape(3, 3) @ A
    return H / H[2, 2]


def test_a_shift_and_a_stretch_need_no_division():
    H = np.array([[2.0, 0, 5], [0, 3, -1], [0, 0, 1]])
    assert np.allclose(apply(H, SQUARE), [[5, -1], [7, -1], [7, 2], [5, 2]])


def test_the_third_number_divides_the_other_two():
    points = np.array([[2.0, 3], [-1, 4], [100, 7]])
    want = [by_hand(TRUE, x, y) for x, y in points]
    assert np.allclose(apply(TRUE, points), want)


def test_a_multiple_of_the_matrix_moves_the_points_alike():
    assert np.allclose(apply(-7 * TRUE, SQUARE), apply(TRUE, SQUARE))


def test_four_corners_land_exactly_on_four_corners():
    photo = np.array([[412.0, 310], [1630, 402], [1788, 2210], [203, 2045]])
    page = np.array([[0.0, 0], [210, 0], [210, 297], [0, 297]])
    H = homography(photo, page)
    assert H.shape == (3, 3) and math.isclose(H[2, 2], 1)
    assert np.allclose(apply(H, photo), page, atol=1e-6)


def test_the_true_matrix_comes_back_from_exact_points():
    src = np.random.default_rng(0).uniform(0, 1000, size=(9, 2))
    assert np.allclose(homography(src, apply(TRUE, src)), TRUE, rtol=1e-6, atol=1e-9)


def test_the_way_back_is_the_inverse():
    src = np.random.default_rng(1).uniform(0, 1000, size=(5, 2))
    back = homography(apply(TRUE, src), src)
    want = np.linalg.inv(TRUE)
    assert np.allclose(back, want / want[2, 2], rtol=1e-6, atol=1e-9)


def test_noisy_points_are_balanced_as_the_page_says():
    rng = np.random.default_rng(2)
    src = rng.uniform([0, 0], [2000, 1100], size=(12, 2))
    dst = apply(TRUE, src) + rng.normal(size=(12, 2)) * 5
    got, want = homography(src, dst), slowly(src, dst)
    assert np.allclose(apply(got, src), apply(want, src), atol=1e-5)


def test_more_points_bring_it_closer_to_the_truth():
    rng, wrong = np.random.default_rng(3), []
    spots = np.array([[200.0, 200], [1000, 550], [1800, 900]])
    for n in (6, 200):
        src = rng.uniform([0, 0], [2000, 1100], size=(n, 2))
        dst = apply(TRUE, src) + rng.normal(size=(n, 2)) * 2
        found = apply(homography(src, dst), spots)
        wrong.append(np.linalg.norm(found - apply(TRUE, spots), axis=1).mean())
    assert wrong[1] < 1 and wrong[1] < wrong[0]


def test_three_pairs_are_not_enough():
    with pytest.raises(ValueError):
        homography(SQUARE[:3], SQUARE[:3])


def test_the_points_stay_as_they_were():
    src, dst = SQUARE * 100, SQUARE + 3
    before = src.copy(), dst.copy()
    homography(src, dst)
    apply(TRUE, src)
    assert np.array_equal(src, before[0]) and np.array_equal(dst, before[1])
