import numpy as np

from _load import load_solution

kmeans_assign = load_solution(__file__).kmeans_assign


def test_points_on_a_line():
    points = np.array([[1.0], [4.0], [9.0], [70.0], [-3.0]])
    assert kmeans_assign(points, np.array([[0.0], [10.0]])).tolist() == [0, 0, 1, 1, 0]


def test_all_features_count():
    # The first feature alone would send the point to center 0,
    # the second alone to center 1.
    centers = np.array([[0.0, 9.0], [9.0, 0.0], [3.0, 3.0]])
    assert kmeans_assign(np.array([[1.0, 1.0]]), centers).tolist() == [2]


def test_the_straight_distance_and_not_the_way_around_the_block():
    # To center 0: 4 straight on.
    # To center 1: 3 and 3, which is 4.24 across and 6 around the block.
    assert kmeans_assign(
        np.array([[0.0, 0.0]]), np.array([[4.0, 0.0], [3.0, 3.0]])
    ).tolist() == [0]
    # To center 0: 5 straight on. To center 1: 3 and 3 again.
    assert kmeans_assign(
        np.array([[0.0, 0.0]]), np.array([[5.0, 0.0], [3.0, 3.0]])
    ).tolist() == [1]


def test_of_equally_near_centers_the_first():
    centers = np.array([[2.0], [0.0], [0.0]])
    assert kmeans_assign(np.array([[1.0], [0.0]]), centers).tolist() == [0, 1]


def test_a_single_center_gets_everything():
    assert (
        kmeans_assign(
            np.random.default_rng(0).normal(size=(7, 3)), np.zeros((1, 3))
        ).tolist()
        == [0] * 7
    )


def test_as_many_points_as_centers():
    # A square table of distances: the smallest one of each column would have
    # the right shape too.
    points, centers = np.array([[0.0], [1.0], [2.0]]), np.array([[0.4], [50.0], [60.0]])
    assert kmeans_assign(points, centers).tolist() == [0, 0, 0]


def test_whole_numbers_and_more_centers_than_points():
    assert kmeans_assign(
        np.array([[5, 5]]), np.array([[0, 0], [9, 9], [6, 5], [5, 7]])
    ).tolist() == [2]


def test_it_agrees_with_a_slow_search():
    rng = np.random.default_rng(1)
    X, C = rng.normal(size=(60, 4)), rng.normal(size=(5, 4))
    want = [min(range(5), key=lambda k: np.linalg.norm(x - C[k])) for x in X]
    assert kmeans_assign(X, C).tolist() == want


def test_the_points_are_left_as_they_were():
    X, C = np.ones((2, 2)), np.zeros((1, 2))
    kmeans_assign(X, C)
    assert (X == 1).all() and (C == 0).all()
