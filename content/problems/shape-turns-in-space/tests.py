import math

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
turn, times, rotate, axis_angle = mod.turn, mod.times, mod.rotate, mod.axis_angle

rng = np.random.default_rng(0)


def matrix(axis, angle):
    """The same turn as a matrix: go to a system with the axis as third direction,
    turn there in the plane, and come back."""
    u = np.array(axis, float) / np.linalg.norm(axis)
    a = np.cross(u, np.eye(3)[np.argmin(np.abs(u))])
    a /= np.linalg.norm(a)
    basis = np.stack([a, np.cross(u, a), u], axis=1)
    c, s = math.cos(angle), math.sin(angle)
    return basis @ [[c, -s, 0], [s, c, 0], [0, 0, 1]] @ basis.T


def some_turn():
    return rng.normal(size=3), rng.uniform(-7, 7)


def test_quarter_turns_around_the_axes():
    for i in range(3):
        q = turn(np.eye(3)[i], math.pi / 2)
        a, b = np.eye(3)[(i + 1) % 3], np.eye(3)[(i + 2) % 3]
        assert np.allclose(rotate(q, a), b) and np.allclose(rotate(q, b), -a)
        assert np.allclose(rotate(q, np.eye(3)[i]), np.eye(3)[i])


def test_the_rules_of_hamilton():
    one, i, j, k = np.eye(4)
    assert np.allclose(times(i, j), k) and np.allclose(times(j, i), -k)
    assert np.allclose(times(times(i, j), k), -one)
    assert all(np.allclose(times(x, x), -one) for x in (i, j, k))


def test_turns_against_matrices():
    for _ in range(40):
        axis, angle = some_turn()
        v = rng.normal(size=3)
        q = turn(list(axis), angle)
        assert math.isclose(np.linalg.norm(q), 1)
        assert np.allclose(rotate(q, list(v)), matrix(axis, angle) @ v)


def test_the_product_does_both_turns():
    for _ in range(40):
        first, then = some_turn(), some_turn()
        both = times(turn(*then), turn(*first))
        v = rng.normal(size=3)
        assert np.allclose(rotate(both, v), matrix(*then) @ matrix(*first) @ v)


def test_the_axis_of_two_turns_stays():
    for _ in range(40):
        first, then = some_turn(), some_turn()
        m = matrix(*then) @ matrix(*first)
        axis, angle = axis_angle(times(turn(*then), turn(*first)))
        assert math.isclose(np.linalg.norm(axis), 1) and 0 <= angle <= math.pi
        assert np.allclose(m @ axis, axis)
        assert np.allclose(matrix(axis, angle), m)


def test_an_angle_beyond_a_half_turn():
    axis, angle = axis_angle(turn([0, 0, 2], 1.5 * math.pi))
    assert np.allclose(axis, [0, 0, -1]) and math.isclose(angle, math.pi / 2)
    axis, angle = axis_angle(-turn([0, 3, 4], 1.0))
    assert np.allclose(axis, [0, 0.6, 0.8]) and math.isclose(angle, 1)


def test_a_tiny_turn_keeps_its_angle():
    axis, angle = axis_angle(turn([1, 2, 2], 1e-9))
    assert math.isclose(angle, 1e-9, rel_tol=1e-6)
    assert np.allclose(axis, [1 / 3, 2 / 3, 2 / 3])


def test_only_two_full_turns_bring_it_back():
    step = turn([1, 1, 0], math.pi / 50)
    q = np.array([1.0, 0, 0, 0])
    for _ in range(100):
        q = times(step, q)
    assert np.allclose(q, [-1, 0, 0, 0])
    for _ in range(100):
        q = times(step, q)
    assert np.allclose(q, [1, 0, 0, 0])
