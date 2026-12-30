import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
triangulate, errors = mod.triangulate, mod.errors

K = np.array([[800.0, 0, 320], [0, 700, 240], [0, 0, 1]])


def camera(x, y, z=0.0):
    """A camera at this place that looks along the third axis."""
    return K @ np.array([[1.0, 0, 0, -x], [0, 1, 0, -y], [0, 0, 1, -z]])


def around(count, seed):
    """Cameras around the origin, each turned a little, about 6 away from it."""
    rng, found = np.random.default_rng(seed), []
    for _ in range(count):
        a, b = rng.uniform(-0.6, 0.6, size=2)
        Ry = np.array(
            [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
        )
        Rx = np.array(
            [[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]
        )
        t = np.array([*rng.normal(size=2) * 0.3, 6.0])
        found.append(K @ np.column_stack([Rx @ Ry, t]))
    return np.array(found)


def look(cameras, points):
    """Where each camera sees each point, one by one."""
    out = np.zeros((len(cameras), len(points), 2))
    for i, P in enumerate(cameras):
        for j, X in enumerate(points):
            u, v, w = P @ [*X, 1.0]
            out[i, j] = u / w, v / w
    return out


def slowly(cameras, pixels):
    """One point: the vector that the equations of the page make smallest."""
    rows = []
    for P, (u, v) in zip(cameras, pixels):
        if not (math.isnan(u) or math.isnan(v)):
            rows += [u * P[2] - P[0], v * P[2] - P[1]]
    values, vectors = np.linalg.eigh(np.array(rows).T @ np.array(rows))
    return vectors[:3, 0] / vectors[3, 0]


def test_two_cameras_side_by_side_find_the_depth():
    # 0.2 apart and 20 pixels of difference: 800 * 0.2 / 20 = 8.
    cameras = np.array([camera(0, 0), camera(0.2, 0)])
    pixels = np.array([[[360.0, 240]], [[340, 240]]])
    assert np.allclose(triangulate(cameras, pixels), [[0.4, 0, 8]])


def test_several_points_come_back_from_three_cameras():
    points = np.random.default_rng(0).uniform(-1, 1, size=(7, 3))
    cameras = around(3, seed=1)
    got = triangulate(cameras, look(cameras, points))
    assert got.shape == (7, 3) and np.allclose(got, points)


def test_a_camera_that_does_not_see_a_point_is_left_out():
    points = np.random.default_rng(2).uniform(-1, 1, size=(4, 3))
    cameras = around(3, seed=3)
    pixels = look(cameras, points)
    pixels[0, 1] = np.nan
    pixels[2, 3] = np.nan
    assert np.allclose(triangulate(cameras, pixels), points)


def test_one_camera_alone_gives_no_point():
    points = np.random.default_rng(4).uniform(-1, 1, size=(3, 3))
    cameras = around(3, seed=5)
    pixels = look(cameras, points)
    pixels[1:, 0] = np.nan
    pixels[:, 2] = np.nan
    got = triangulate(cameras, pixels)
    assert np.isnan(got[[0, 2]]).all() and np.allclose(got[1], points[1])


def test_noisy_pixels_are_balanced_as_the_page_says():
    rng = np.random.default_rng(6)
    points, cameras = rng.uniform(-1, 1, size=(6, 3)), around(4, seed=7)
    pixels = look(cameras, points) + rng.normal(size=(4, 6, 2)) * 3
    pixels[2, 0] = np.nan
    want = [slowly(cameras, pixels[:, j]) for j in range(6)]
    assert np.allclose(triangulate(cameras, pixels), want, atol=1e-6)


def test_the_error_is_a_distance_in_the_picture():
    cameras = np.array([camera(0, 0), camera(0.2, 0)])
    points = np.array([[0.4, 0, 8], [0, 0, 2], [0.1, 0.1, 3]])
    pixels = look(cameras, points)
    pixels[1, 0] += [3, -4]
    pixels[0, 2] = np.nan
    got = errors(cameras, points, pixels)
    assert got.shape == (2, 3)
    assert np.allclose(got, [[0, 0, np.nan], [5, 0, 0]], equal_nan=True, atol=1e-9)


def test_two_cameras_miss_a_wrong_pair_that_three_find():
    cameras = np.array([camera(0, 0), camera(0.2, 0), camera(0, 0.2)])
    pixels = look(cameras, np.array([[0.1, 0.1, 5]]))
    pixels[1, 0, 0] += 10
    two = triangulate(cameras[:2], pixels[:2])
    assert two[0, 2] > 7 and errors(cameras[:2], two, pixels[:2]).max() < 1e-6
    three = triangulate(cameras, pixels)
    assert errors(cameras, three, pixels).max() > 2


def test_what_is_passed_in_stays_as_it_was():
    cameras, points = around(3, seed=8), np.zeros((2, 3))
    pixels = look(cameras, points)
    pixels[0, 1] = np.nan
    before = cameras.copy(), points.copy(), pixels.copy()
    triangulate(cameras, pixels)
    errors(cameras, points, pixels)
    for x, old in zip((cameras, points, pixels), before):
        assert np.array_equal(x, old, equal_nan=True)
