import numpy as np

from _load import load_solution

_module = load_solution(__file__)
slope_along = _module.slope_along
headings = _module.headings


def bump(x):
    return 5 - x[0] ** 2 - 2 * x[1] ** 2 + x[0] * x[1]


def test_along_an_axis_it_is_the_partial_derivative():
    f = lambda x: x[0] ** 2 * x[1]
    x = np.array([3.0, 2.0])
    assert np.isclose(slope_along(f, x, np.array([1.0, 0.0])), 12)
    assert np.isclose(slope_along(f, x, np.array([0.0, 1.0])), 9)
    assert np.isclose(slope_along(f, x, np.array([0.0, -1.0])), -9)


def test_the_length_of_the_direction_plays_no_part():
    x = np.array([1.0, 0.5])
    got = [slope_along(bump, x, s * np.array([1.0, 2.0])) for s in (0.01, 1, 300)]
    assert np.allclose(got, got[0]) and isinstance(got[0], float)


def test_agrees_with_a_small_step_in_that_direction():
    f = lambda x: np.sin(x[0]) * np.exp(x[1]) + x[2] ** 3
    rng = np.random.default_rng(0)
    for _ in range(10):
        x, u = rng.normal(size=(2, 3))
        u /= np.linalg.norm(u)
        want = (f(x + 1e-5 * u) - f(x - 1e-5 * u)) / 2e-5
        assert np.isclose(slope_along(f, x, u), want, atol=1e-6)


def test_both_headings_have_the_right_slope():
    x = np.array([1.0, -1.0])
    for rise in (0.5, 2.0, -1.5):
        for u in headings(bump, x, rise):
            assert u.shape == (2,) and np.isclose(np.linalg.norm(u), 1)
            want = (bump(x + 1e-5 * u) - bump(x - 1e-5 * u)) / 2e-5
            assert np.isclose(want, rise, atol=1e-6), rise


def test_level_ways_stand_at_a_right_angle_to_the_steepest_one():
    east = lambda x: 2 * x[0]
    left, right = headings(east, np.zeros(2), 0)
    assert np.allclose(left, [0, 1], atol=1e-6) and np.allclose(
        right, [0, -1], atol=1e-6
    )


def test_left_comes_first():
    # Steepest to the north: left of it is the west.
    # Then steepest to the west: left of it is the south.
    left, right = headings(lambda x: x[1], np.zeros(2), 0.6)
    assert np.allclose(left, [-0.8, 0.6], atol=1e-6) and np.allclose(
        right, [0.8, 0.6], atol=1e-6
    )
    left, _ = headings(lambda x: -x[0], np.zeros(2), 0.6)
    assert np.allclose(left, [-0.6, -0.8], atol=1e-6)


def test_a_hill_that_is_not_steep_enough():
    f = lambda x: 0.3 * x[0] + 0.4 * x[1]
    assert (
        headings(f, np.zeros(2), 0.51) is None
        and headings(f, np.zeros(2), -0.51) is None
    )
    assert (
        headings(f, np.zeros(2), 0.49) is not None
        and headings(f, np.zeros(2), -0.49) is not None
    )


def test_nothing_is_changed():
    x, u = np.array([1.0, 2.0]), np.array([3.0, 4.0])
    slope_along(bump, x, u)
    headings(bump, x, 0.1)
    assert x.tolist() == [1, 2] and u.tolist() == [3, 4]
