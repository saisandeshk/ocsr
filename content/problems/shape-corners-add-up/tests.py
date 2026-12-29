import math
import time
from itertools import combinations

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
defects, density, total = mod.defects, mod.density, mod.total

TETRA = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]], float)
OCTA = np.array(
    [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float
)
OCTA_FACES = [(a, b, c) for a in (0, 1) for b in (2, 3) for c in (4, 5)]


def doughnut(m, n, large, small):
    points, faces = [], []
    for i in range(m):
        for j in range(n):
            u, v = 2 * math.pi * i / m, 2 * math.pi * j / n
            reach = large + small * math.cos(v)
            points.append(
                (reach * math.cos(u), reach * math.sin(u), small * math.sin(v))
            )
            a, b = i * n + j, (i + 1) % m * n + j
            c, d = i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n
            faces += [(a, b, d), (c, a, d)]
    return np.array(points), faces


def by_hand(points, faces, corner):
    """The angles with the law of cosines, the areas with the formula of Heron."""
    turn = space = 0
    for t in faces:
        if corner in t:
            b, c = [x for x in t if x != corner]
            x, y, z = [
                math.dist(points[p], points[q])
                for p, q in ((corner, b), (corner, c), (b, c))
            ]
            turn += math.acos((x * x + y * y - z * z) / (2 * x * y))
            s = (x + y + z) / 2
            space += math.sqrt(s * (s - x) * (s - y) * (s - z))
    return 2 * math.pi - turn, space


def test_the_corners_of_regular_solids():
    # Three and four regular triangles meet at a corner.
    assert np.allclose(defects(TETRA, list(combinations(range(4), 3))), math.pi)
    assert np.allclose(defects(OCTA, OCTA_FACES), 2 * math.pi / 3)


def test_a_flat_corner_has_no_curvature():
    points = np.vstack([TETRA, TETRA[:3].mean(axis=0)])
    faces = [(0, 1, 4), (1, 2, 4), (2, 0, 4), (0, 1, 3), (1, 2, 3), (0, 2, 3)]
    found = defects(points, faces)
    assert (
        np.allclose(found, [math.pi] * 4 + [0], atol=1e-9) and total(points, faces) == 2
    )


def test_dented_solids_against_a_measurement_by_hand():
    rng = np.random.default_rng(0)
    for _ in range(10):
        points = OCTA + rng.uniform(-0.4, 0.4, OCTA.shape)
        want = [by_hand(points, OCTA_FACES, k) for k in range(6)]
        assert np.allclose(defects(points, OCTA_FACES), [w[0] for w in want], atol=1e-9)
        assert np.allclose(density(points, OCTA_FACES), [3 * d / s for d, s in want])


def test_the_total_does_not_care_about_dents():
    rng = np.random.default_rng(1)
    points, faces = doughnut(9, 7, 3, 1)
    for _ in range(10):
        assert total(OCTA + rng.uniform(-0.4, 0.4, OCTA.shape), OCTA_FACES) == 2
        assert total(points + rng.uniform(-0.3, 0.3, points.shape), faces) == 0
    assert isinstance(total(points, faces), int)


def test_two_solids_side_by_side():
    points = np.vstack([OCTA, OCTA + 5])
    faces = OCTA_FACES + [tuple(c + 6 for c in t) for t in OCTA_FACES]
    assert total(points, faces) == 4


def test_the_density_of_a_doughnut():
    points, faces = doughnut(96, 48, 2, 1)
    found = density(points, np.array(faces)).reshape(96, 48)
    v = 2 * np.pi * np.arange(48) / 48
    assert np.abs(found - np.cos(v) / (2 + np.cos(v))).max() < 0.005


def test_the_density_depends_on_the_scale():
    assert np.allclose(density(3 * OCTA, OCTA_FACES), density(OCTA, OCTA_FACES) / 9)
    assert np.allclose(defects(3 * OCTA, OCTA_FACES), defects(OCTA, OCTA_FACES))


def test_twenty_thousand_triangles_in_time():
    points, faces = doughnut(200, 50, 2, 1)
    start = time.thread_time()
    assert total(points, faces) == 0 and len(density(points, faces)) == 10000
    assert time.thread_time() - start < 2
