import warnings

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
distances = _module.distances
nearest = _module.nearest


def test_three_east_and_four_north():
    X, q = np.array([[13.0, 24.0]]), np.array([10.0, 20.0])
    assert [distances(X, q, p)[0] for p in (1, 2, np.inf)] == pytest.approx([7, 5, 4])


def test_a_distance_for_each_point():
    X = np.random.default_rng(0).normal(size=(6, 3))
    assert distances(X, X[2], 2).shape == (6,) and distances(X[:3], X[2], 1).shape == (
        3,
    )


def test_agrees_with_numpy():
    rng = np.random.default_rng(1)
    X, q = rng.normal(size=(8, 5)), rng.normal(size=5)
    for p in (1, 1.5, 2, 3, 10, np.inf):
        assert np.allclose(distances(X, q, p), np.linalg.norm(X - q, ord=p, axis=1)), p


def test_large_powers_do_not_overflow():
    X = np.array([[300.0, 400.0, -100.0], [0.2, 0.2, 0.1], [0.0, 0.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = distances(X, np.zeros(3), 1000)
    assert np.allclose(got, [400, 0.2 * 2**0.001, 0], rtol=1e-9)


def test_the_nearest_point_depends_on_p():
    X, q = np.array([[2.0, 2.0, 2.0], [0.0, 0.0, 5.0], [0.0, 3.0, 2.9]]), np.zeros(3)
    assert [nearest(X, q, p) for p in (1, 2, np.inf)] == [1, 0, 0]
    assert nearest(X[1:], q, np.inf) == 1 and isinstance(nearest(X, q, 1), int)


def test_the_first_of_equally_close_points():
    X = np.array([[9.0, 0.0], [0.0, 2.0], [2.0, 0.0], [-2.0, 0.0]])
    assert nearest(X, np.zeros(2), 3) == 1


def test_a_detour_is_never_shorter():
    rng = np.random.default_rng(2)
    for p in (1, 1.3, 2, 7, np.inf):
        a, b, c = rng.normal(size=(3, 200, 4))
        for i in range(200):
            ab, bc, ac = (
                distances(u[i : i + 1], v[i], p)[0] for u, v in ((a, b), (b, c), (a, c))
            )
            assert ac <= ab + bc + 1e-12, p


def test_powers_below_one_are_refused():
    for p in (0.5, 0, -1):
        with pytest.raises(ValueError):
            distances(np.zeros((1, 2)), np.ones(2), p)


def test_whole_numbers_and_unchanged_inputs():
    X, q = np.array([[1, 2], [3, 4]]), np.array([1, 1])
    assert np.allclose(distances(X, q, 1), [1, 5])
    assert X.tolist() == [[1, 2], [3, 4]] and q.tolist() == [1, 1]
