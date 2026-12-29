import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
project, rays = mod.project, mod.rays

K = np.array([[500.0, 0, 320], [0, 400, 240], [0, 0, 1]])
SKEWED = np.array([[500.0, 30, 320], [0, 400, 240], [0, 0, 1]])
I, ZERO = np.eye(3), np.zeros(3)


def turned(seed):
    """Some rotation that is not its own transpose, and a shift."""
    rng = np.random.default_rng(seed)
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    return q * np.sign(np.linalg.det(q)), rng.normal(size=3)


def by_hand(K, R, t, p):
    """One point, number by number."""
    c = [sum(R[i][j] * p[j] for j in range(3)) + t[i] for i in range(3)]
    x, y = c[0] / c[2], c[1] / c[2]
    return K[0][0] * x + K[0][1] * y + K[0][2], K[1][1] * y + K[1][2], c[2]


def test_a_point_straight_ahead_lands_in_the_middle():
    pixels, depth = project(K, I, ZERO, np.array([[0.0, 0, 7]]))
    assert np.allclose(pixels, [[320, 240]]) and np.allclose(depth, [7])


def test_twice_as_far_is_half_as_far_from_the_middle():
    points = np.array([[1.0, 2, 4], [1, 2, 8]])
    pixels, depth = project(K, I, ZERO, points)
    assert np.allclose(pixels, [[445, 440], [382.5, 340]])
    assert np.allclose(depth, [4, 8])


def test_the_world_is_turned_first_and_shifted_then():
    # A quarter turn: what lies along x in the world lies straight ahead.
    R = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])
    pixels, depth = project(K, R, np.array([0.0, 0, 2]), np.array([[3.0, 0, -1]]))
    assert np.allclose(depth, [5]) and np.allclose(pixels, [[420, 240]])


def test_many_points_agree_with_the_sum_by_hand():
    R, t = turned(1)
    points = np.random.default_rng(2).normal(size=(40, 3)) * 3
    pixels, depth = project(SKEWED, R, t, points)
    assert pixels.shape == (40, 2) and depth.shape == (40,)
    for p, (u, v), z in zip(points, pixels, depth):
        want_u, want_v, want_z = by_hand(SKEWED, R, t, p)
        assert math.isclose(z, want_z, abs_tol=1e-9)
        if want_z > 0:
            assert np.allclose([u, v], [want_u, want_v])


def test_nothing_behind_the_camera_is_in_the_picture():
    points = np.array([[1.0, 1, -4], [1, 1, 0], [1, 1, 4]])
    pixels, depth = project(K, I, ZERO, points)
    assert np.isnan(pixels[:2]).all() and np.isfinite(pixels[2]).all()
    assert np.allclose(depth, [-4, 0, 4])


def test_the_rays_start_where_the_camera_stands():
    R, t = turned(3)
    place, _ = rays(K, R, t, np.array([[0.0, 0]]))
    assert place.shape == (3,) and np.allclose(R @ place + t, 0)


def test_the_middle_of_the_picture_looks_straight_ahead():
    R, t = turned(4)
    _, directions = rays(K, R, t, np.array([[320.0, 240]]))
    assert np.allclose(directions, [R[2]])


def test_every_point_lies_on_the_ray_of_its_pixel():
    R, t = turned(5)
    points = np.random.default_rng(6).normal(size=(60, 3)) * 4
    pixels, depth = project(SKEWED, R, t, points)
    points, pixels = points[depth > 0], pixels[depth > 0]
    place, directions = rays(SKEWED, R, t, pixels)
    assert directions.shape == (len(points), 3)
    assert np.allclose(np.linalg.norm(directions, axis=1), 1)
    far = np.linalg.norm(points - place, axis=1)
    assert np.allclose(place + far[:, None] * directions, points)


def test_what_is_passed_in_stays_as_it_was():
    R, t = turned(7)
    points, pixels = np.array([[1.0, 2, -30], [1, 2, 30]]), np.array([[5.0, 6]])
    before = [x.copy() for x in (K, R, t, points, pixels)]
    project(K, R, t, points)
    rays(K, R, t, pixels)
    for x, old in zip((K, R, t, points, pixels), before):
        assert np.array_equal(x, old)
