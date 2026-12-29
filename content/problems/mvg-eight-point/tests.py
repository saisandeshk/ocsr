import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
fundamental, line_distance = mod.fundamental, mod.line_distance

K = np.array([[800.0, 0, 640], [0, 800, 360], [0, 0, 1]])
A = 0.15
R = np.array([[math.cos(A), 0, math.sin(A)], [0, 1, 0], [-math.sin(A), 0, math.cos(A)]])
T = np.array([-1.0, 0.3, 0.1])


def views(count, seed, noise=0.0):
    """The same points of the world in two pictures."""
    rng = np.random.default_rng(seed)
    X = rng.uniform([-3, -2, 5], [3, 2, 12], size=(count, 3))
    a, b = X @ K.T, (X @ R.T + T) @ K.T
    a, b = a[:, :2] / a[:, 2:], b[:, :2] / b[:, 2:]
    return a + rng.normal(size=a.shape) * noise, b + rng.normal(size=b.shape) * noise


def truth():
    """F from the two cameras, without any points: the shift as a cross product."""
    x, y, z = T
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    F = np.linalg.inv(K).T @ cross @ R @ np.linalg.inv(K)
    return F / np.linalg.norm(F)


def alike(F, G, atol):
    """Equal up to the sign, which nobody can know."""
    return np.allclose(F, G, atol=atol, rtol=0) or np.allclose(F, -G, atol=atol, rtol=0)


def slowly(x1, x2):
    """The method of the page, pair by pair."""

    def frame(x):
        m = x.mean(axis=0)
        s = math.sqrt(2) / np.mean([math.dist(p, m) for p in x])
        return np.diag([s, s, 1]) @ [[1, 0, -m[0]], [0, 1, -m[1]], [0, 0, 1]]

    M1, M2 = frame(x1), frame(x2)
    rows = []
    for p, q in zip(x1, x2):
        rows.append(np.outer(M2 @ [*q, 1], M1 @ [*p, 1]).ravel())
    F = np.linalg.eigh(np.array(rows).T @ np.array(rows))[1][:, 0].reshape(3, 3)
    v = np.linalg.eigh(F.T @ F)[1][:, 0]
    F = M2.T @ (F - np.outer(F @ v, v)) @ M1
    return F / np.linalg.norm(F)


def test_the_distance_from_a_line_by_hand():
    # The line of every point is 3u + 4v - 10 = 0.
    F = np.array([[0.0, 0, 3], [0, 0, 4], [0, 0, -10]])
    x2 = np.array([[2.0, 1], [0, 0], [5, 5]])
    assert np.allclose(line_distance(F, np.ones((3, 2)), x2), [0, 2, 5])


def test_the_line_is_that_of_the_first_picture_in_the_second():
    x1, x2 = views(20, seed=0)
    assert np.allclose(line_distance(truth(), x1, x2), 0, atol=1e-6)
    assert line_distance(truth(), x2, x1).max() > 1


def test_the_distance_does_not_depend_on_the_size_of_the_matrix():
    x1, x2 = views(6, seed=1, noise=4)
    want = line_distance(truth(), x1, x2)
    assert want.shape == (6,) and want.min() >= 0
    assert np.allclose(line_distance(-50 * truth(), x1, x2), want)


def test_exact_points_give_the_matrix_of_the_cameras():
    for count in (8, 30):
        F = fundamental(*views(count, seed=2))
        assert F.shape == (3, 3) and alike(F, truth(), atol=1e-6)


def test_the_result_has_rank_two_and_length_one():
    F = fundamental(*views(15, seed=3, noise=2))
    values = np.linalg.svd(F)[1]
    assert values[2] < 1e-12 and values[1] > 1e-7
    assert math.isclose(np.linalg.norm(F), 1)


def test_noisy_points_are_balanced_as_the_page_says():
    for seed in range(4, 8):
        x1, x2 = views(12, seed, noise=1)
        got, want = fundamental(x1, x2), slowly(x1, x2)
        close = line_distance(got, x1, x2), line_distance(want, x1, x2)
        assert np.allclose(*close, atol=1e-4)


def test_other_points_lie_on_their_lines_in_spite_of_the_noise():
    F = fundamental(*views(100, seed=8, noise=0.5))
    assert line_distance(F, *views(50, seed=9)).mean() < 0.5


def test_seven_pairs_are_not_enough():
    with pytest.raises(ValueError):
        fundamental(*views(7, seed=10))


def test_the_points_stay_as_they_were():
    x1, x2 = views(9, seed=11)
    before = x1.copy(), x2.copy()
    line_distance(fundamental(x1, x2), x1, x2)
    assert np.array_equal(x1, before[0]) and np.array_equal(x2, before[1])
