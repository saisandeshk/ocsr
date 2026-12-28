import numpy as np

from _load import load_solution

kmeans_update_centroids = load_solution(__file__).kmeans_update_centroids
kmeans_assign = load_solution("unsupervised-kmeans-assignment").kmeans_assign


def test_each_center_moves_to_the_mean_of_its_points():
    points = np.array([[0.0], [6.0], [2.0], [10.0]])
    got = kmeans_update_centroids(
        points, np.array([0, 1, 0, 1]), np.array([[5.0], [5.0]])
    )
    assert np.allclose(got, [[1.0], [8.0]])


def test_each_feature_has_a_mean_of_its_own():
    points = np.array([[0.0, 10.0], [2.0, 30.0], [7.0, 7.0]])
    got = kmeans_update_centroids(points, np.array([1, 1, 0]), np.zeros((2, 2)))
    assert np.allclose(got, [[7.0, 7.0], [1.0, 20.0]])


def test_a_center_without_points_stays():
    with np.errstate(all="raise"):
        got = kmeans_update_centroids(
            np.array([[4.0]]), np.array([1]), np.array([[-1.0], [0.0], [99.0]])
        )
    assert np.allclose(got, [[-1.0], [4.0], [99.0]])


def test_centers_of_whole_numbers():
    got = kmeans_update_centroids(
        np.array([[1], [2]]), np.array([0, 0]), np.array([[7], [3]])
    )
    assert np.allclose(got, [[1.5], [3.0]])


def test_the_old_centers_are_left_as_they_were():
    centers = np.array([[5.0], [6.0]])
    got = kmeans_update_centroids(np.array([[1.0], [2.0]]), np.array([0, 1]), centers)
    got[:] = 77
    assert np.array_equal(centers, [[5.0], [6.0]])


def cost(X, assigned, centers):
    return np.sum((X - centers[assigned]) ** 2)


def test_neither_step_makes_the_sum_of_squares_grow():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(80, 2))
    centers = X[:5].copy()
    last = np.inf
    for _ in range(12):
        assigned = kmeans_assign(X, centers)
        near = cost(X, assigned, centers)
        centers = kmeans_update_centroids(X, assigned, centers)
        middle = cost(X, assigned, centers)
        assert last + 1e-9 >= near >= middle - 1e-9
        last = middle


def test_three_heaps_are_found():
    rng = np.random.default_rng(1)
    heaps = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    X = np.vstack([h + rng.normal(size=(30, 2)) for h in heaps])
    centers = X[[0, 30, 60]]
    for _ in range(10):
        centers = kmeans_update_centroids(X, kmeans_assign(X, centers), centers)
    assert np.allclose(centers, heaps, atol=0.6)
