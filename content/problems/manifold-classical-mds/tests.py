import numpy as np

from _load import load_solution

classical_mds = load_solution(__file__).classical_mds


def distances(X):
    return np.sqrt(((X[:, None] - X) ** 2).sum(axis=2))


def test_two_points_on_a_line():
    places, values = classical_mds(np.array([[0.0, 6.0], [6.0, 0.0]]), 1)
    assert (
        places.shape == (2, 1)
        and np.allclose(np.sort(places[:, 0]), [-3, 3])
        and np.allclose(values, [18, 0])
    )


def test_the_corners_of_a_rectangle():
    X = np.array([[0.0, 0.0], [3.0, 0.0], [3.0, 4.0], [0.0, 4.0]])
    places, values = classical_mds(distances(X), 2)
    # Four times 2 squared, and four times 1.5 squared.
    assert np.allclose(values, [16, 9, 0, 0]) and np.allclose(
        distances(places), distances(X)
    )


def test_any_points_come_back_with_their_distances():
    rng = np.random.default_rng(0)
    for N, D in ((8, 3), (20, 5), (4, 6)):
        X = rng.normal(5, 2, size=(N, D))
        k = min(D, N)
        places, values = classical_mds(distances(X), k)
        assert places.shape == (N, k) and values.shape == (N,)
        assert np.allclose(distances(places), distances(X)) and np.allclose(
            places.mean(axis=0), 0
        )


def test_the_first_coordinate_has_the_largest_spread():
    X = np.random.default_rng(1).normal(size=(30, 3)) * [1, 10, 3]
    places, values = classical_mds(distances(X), 3)
    assert (
        np.allclose((places**2).sum(axis=0), values[:3])
        and values[0] > values[1] > values[2]
    )


def test_fewer_dimensions_are_those_of_pca():
    X = np.random.default_rng(2).normal(size=(25, 4)) * [5, 3, 1, 0.5]
    U, s, _ = np.linalg.svd(X - X.mean(axis=0), full_matrices=False)
    want = U[:, :2] * s[:2]
    places, values = classical_mds(distances(X), 2)
    assert np.allclose(places @ places.T, want @ want.T) and np.allclose(
        values[:4], s**2
    )


def test_an_impossible_table_has_a_negative_eigenvalue():
    star = 2.0 * (1 - np.eye(5))
    star[0, 1:] = star[1:, 0] = 1
    places, values = classical_mds(star, 5)
    assert values[-1] < -0.1 and np.isfinite(places).all() and not places[:, -1].any()


def test_the_eigenvalues_come_from_the_largest_to_the_smallest():
    D = distances(np.random.default_rng(3).normal(size=(12, 4)))
    values = classical_mds(D, 1)[1]
    assert (np.diff(values) <= 1e-9).all() and np.isclose(
        values.sum(), (D**2).sum() / 24
    )


def test_the_table_stays_as_it_is():
    D = np.array([[0.0, 2.0], [2.0, 0.0]])
    classical_mds(D, 2)
    assert D.tolist() == [[0, 2], [2, 0]]
