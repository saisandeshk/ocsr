import math

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
place, distance, angles, area = mod.place, mod.distance, mod.angles, mod.area


def some_points(seed, count):
    points = np.random.default_rng(seed).normal(size=(count, 3))
    return points / np.linalg.norm(points, axis=1, keepdims=True)


def some_triangles(seed, count):
    """Triangles whose corners are not close to a great circle."""
    for a, b, c in some_points(seed, 3 * count).reshape(-1, 3, 3):
        if abs(np.linalg.det([a, b, c])) > 0.01:
            yield a, b, c


def test_places_on_the_globe():
    assert np.allclose(place(90, 77), [0, 0, 1]) and np.allclose(place(0, 0), [1, 0, 0])
    assert np.allclose(place(0, -90), [0, -1, 0])
    assert np.allclose(place(-30, 180), [-math.sqrt(3) / 2, 0, -0.5])


def test_distances_from_latitude_and_longitude():
    # The formula of the navigators, with half angles.
    rng = np.random.default_rng(0)
    for _ in range(50):
        p1, p2 = np.radians(rng.uniform(-90, 90, 2))
        l1, l2 = np.radians(rng.uniform(-180, 180, 2))
        half = (
            math.sin((p2 - p1) / 2) ** 2
            + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
        )
        a, b = place(*np.degrees([p1, l1])), place(*np.degrees([p2, l2]))
        assert math.isclose(
            distance(a, b), 2 * math.asin(math.sqrt(half)), abs_tol=1e-9
        )


def test_tiny_and_nearly_half_distances():
    for d in (1e-3, 1e-7, 1e-10):
        a, b = np.array([1.0, 0, 0]), np.array([math.cos(d), 0, math.sin(d)])
        assert math.isclose(distance(a, b), d, rel_tol=1e-12, abs_tol=1e-15)
        assert abs(math.pi - distance(a, -b) - d) < 1e-14
    assert distance(a, a) == 0


def test_the_law_of_cosines_on_the_sphere():
    for a, b, c in some_triangles(1, 60):
        x, y, z = distance(b, c), distance(c, a), distance(a, b)
        for angle, far, one, two in zip(
            angles(a, b, c), (x, y, z), (y, z, x), (z, x, y)
        ):
            want = (math.cos(far) - math.cos(one) * math.cos(two)) / (
                math.sin(one) * math.sin(two)
            )
            assert math.isclose(math.cos(angle), want, abs_tol=1e-8)


def test_the_area_without_the_angles():
    # The solid angle from a determinant and dot products.
    for a, b, c in some_triangles(2, 60):
        below = 1 + a @ b + b @ c + c @ a
        want = 2 * math.atan2(abs(np.linalg.det([a, b, c])), below)
        assert math.isclose(area(a, b, c), want, abs_tol=1e-9)


def test_the_faces_of_solids_cover_the_sphere():
    octant = [np.eye(3)[i] for i in range(3)]
    assert np.allclose(angles(*octant), math.pi / 2)
    assert math.isclose(area(*octant), math.pi / 2)
    solid = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) / math.sqrt(3)
    assert np.allclose(angles(*solid[:3]), 2 * math.pi / 3)
    assert math.isclose(area(*solid[:3]), math.pi)


def test_a_small_triangle_is_nearly_flat():
    a, b, c = place(0, 0), place(0, 0.03), place(0.04, 0)
    side = math.radians(0.01)
    assert abs(sum(angles(a, b, c)) - math.pi) < 1e-6
    assert math.isclose(math.degrees(angles(a, b, c)[1]), 53.1301, abs_tol=1e-3)
    assert abs(area(a, b, c) - 6 * side**2) < 1e-9
