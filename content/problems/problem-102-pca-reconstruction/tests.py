import numpy as np

from _load import load_solution

_module = load_solution(__file__)
normal_directions, rebuild, strangeness = (
    _module.normal_directions,
    _module.rebuild,
    _module.strangeness,
)


def _random(N=40, d=5, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, d))
        * np.array([5.0, 3, 2, 1, 0.5])[:d]
        @ np.linalg.qr(rng.normal(size=(d, d)))[0]
        + 7
    )


def test_a_line_through_the_mean():
    X = np.array([[1.0, 2], [2, 4], [3, 6]])
    mean, V = normal_directions(X, 1)
    assert np.allclose(mean, [2, 4]) and V.shape == (2, 1)
    assert (
        np.allclose(np.abs(V[:, 0]), np.array([1, 2]) / np.sqrt(5))
        and V[0, 0] * V[1, 0] > 0
    )


def test_the_directions_of_the_largest_spread():
    X = _random()
    mean, V = normal_directions(X, 3)
    values, vectors = np.linalg.eigh(np.cov(X.T))
    want = vectors[:, ::-1][:, :3]
    assert V.shape == (5, 3) and np.allclose(V.T @ V, np.eye(3))
    assert np.allclose(np.abs(np.sum(V * want, axis=0)), 1)


def test_rebuilding_by_hand():
    # The direction is the first axis, and the mean is (1, 10, 100).
    mean, V = np.array([1.0, 10, 100]), np.array([[1.0], [0], [0]])
    X = np.array([[4.0, 11, 98], [0, 10, 100]])
    assert np.allclose(rebuild(X, mean, V), [[4, 10, 100], [0, 10, 100]])
    assert np.allclose(strangeness(X, mean, V), [5, 0])


def test_the_sign_of_a_direction_is_free():
    X = _random(seed=1)
    mean, V = normal_directions(X, 2)
    assert np.allclose(rebuild(X, mean, V), rebuild(X, mean, V * [1, -1]))


def test_all_directions_rebuild_everything():
    X = _random(seed=2)
    mean, V = normal_directions(X, 5)
    assert np.allclose(rebuild(X, mean, V), X) and np.allclose(
        strangeness(X, mean, V), 0
    )


def test_what_is_lost_are_the_values_left_out():
    X = _random(seed=3)
    s = np.linalg.svd(X - X.mean(axis=0), compute_uv=False)
    for k in (1, 2, 4):
        lost = strangeness(X, *normal_directions(X, k))
        assert lost.shape == (40,) and np.isclose(lost.sum(), np.sum(s[k:] ** 2))


def test_new_rows_are_compared_with_the_old_mean():
    # A shift of all new rows, across the direction, has to be seen.
    X = np.column_stack([np.arange(-5.0, 6), np.zeros(11)])
    mean, V = normal_directions(X, 1)
    assert np.allclose(strangeness(np.array([[1.0, 2], [3, 2], [9, 2]]), mean, V), 4)


def test_fewer_rows_than_columns():
    X = np.random.default_rng(4).normal(size=(4, 9))
    mean, V = normal_directions(X, 3)
    assert V.shape == (9, 3) and np.allclose(rebuild(X, mean, V), X)


def test_the_rows_stay_as_they_were():
    X = _random(seed=5)
    before = X.copy()
    strangeness(X, *normal_directions(X, 2))
    assert np.array_equal(X, before)
