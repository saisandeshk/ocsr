import numpy as np

from _load import load_solution

nearest_on_segment = load_solution(__file__).nearest_on_segment


def at(p, a, b):
    return nearest_on_segment(np.array(p), np.array(a), np.array(b))


def test_beside_a_road_along_an_axis():
    assert np.allclose(at([3.0, 4.0], [0.0, 0.0], [10.0, 0.0]), [3, 0])


def test_a_slanted_road_that_does_not_start_at_zero():
    # Along (3, 4), one fifth of the way.
    assert np.allclose(at([0.0, 3.25], [1.0, 1.0], [4.0, 5.0]), [1.72, 1.96])


def test_beyond_either_end_it_is_the_end():
    assert np.allclose(at([13.0, 4.0], [0.0, 0.0], [10.0, 0.0]), [10, 0])
    assert np.allclose(at([-1.0, -5.0], [1.0, 1.0], [4.0, 5.0]), [1, 1])
    assert np.allclose(at([9.0, 5.0], [1.0, 1.0], [4.0, 5.0]), [4, 5])


def test_a_point_on_the_road_stays_where_it_is():
    a, b = np.array([1.0, -2.0, 0.5]), np.array([3.0, 4.0, 5.0])
    for t in (0, 0.3, 1):
        assert np.allclose(nearest_on_segment(a + t * (b - a), a, b), a + t * (b - a))


def test_a_road_without_length_is_a_point():
    got = at([5.0, 5.0], [2.0, 3.0], [2.0, 3.0])
    assert np.allclose(got, [2, 3])


def test_both_directions_of_the_road_agree():
    rng = np.random.default_rng(0)
    for _ in range(20):
        p, a, b = rng.normal(size=(3, 4))
        assert np.allclose(nearest_on_segment(p, a, b), nearest_on_segment(p, b, a))


def test_no_other_place_on_the_road_is_closer():
    rng = np.random.default_rng(1)
    for D in (1, 2, 3, 8):
        for _ in range(20):
            p, a, b = 3 * rng.normal(size=(3, D))
            best = np.linalg.norm(p - nearest_on_segment(p, a, b))
            places = a + np.linspace(0, 1, 501)[:, None] * (b - a)
            nearest = np.linalg.norm(p - places, axis=1).min()
            assert best <= nearest + 1e-12 and nearest - best < 0.03


def test_whole_numbers_and_unchanged_inputs():
    p, a, b = np.array([3, 1]), np.array([0, 0]), np.array([4, 4])
    assert np.allclose(nearest_on_segment(p, a, b), [2, 2])
    assert (p.tolist(), a.tolist(), b.tolist()) == ([3, 1], [0, 0], [4, 4])
