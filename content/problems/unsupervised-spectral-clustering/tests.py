import numpy as np

from _load import load_solution

mod = load_solution(__file__)
threads, coordinates, spectral_clustering = (
    mod.threads,
    mod.coordinates,
    mod.spectral_clustering,
)


def same_groups(labels, truth):
    return np.array_equal(labels[:, None] == labels, truth[:, None] == truth)


def pieces(sizes, inside=1.0, between=0.0):
    group = np.repeat(np.arange(len(sizes)), sizes)
    W = np.where(group[:, None] == group, inside, between)
    np.fill_diagonal(W, 0)
    return W, group


def test_threads_get_weaker_with_the_distance():
    W = threads(np.array([[0.0, 0.0], [3.0, 4.0], [0.0, 1.0]]), 2.0)
    assert (
        np.allclose(W[0], [0, np.exp(-25 / 8), np.exp(-1 / 8)])
        and np.allclose(W, W.T)
        and not np.diag(W).any()
    )


def test_zeros_among_the_eigenvalues_count_the_pieces():
    W, _ = pieces([4, 3, 6])
    values = coordinates(W, 5)[1]
    assert values.shape == (5,) and np.allclose(values[:3], 0) and values[3] > 0.5


def test_the_eigenvalues_of_a_path_of_three():
    # The normalized Laplacian of o - o - o has the eigenvalues 0, 1 and 2.
    W = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
    assert np.allclose(coordinates(W, 3)[1], [0, 1, 2])


def test_in_new_coordinates_each_piece_is_one_point():
    W, group = pieces([4, 3, 6])
    W[:4, :4] *= [[1, 2, 3, 4], [2, 1, 5, 6], [3, 5, 1, 7], [4, 6, 7, 1]]
    Z, _ = coordinates(W, 3)
    # Dot products do not depend on the signs or the order of the vectors.
    assert Z.shape == (13, 3) and np.allclose(Z @ Z.T, group[:, None] == group)


def test_all_rows_have_the_length_one():
    X = np.random.default_rng(0).normal(size=(30, 2))
    Z, values = coordinates(threads(X, 1.0), 4)
    assert (
        np.allclose(np.linalg.norm(Z, axis=1), 1)
        and np.allclose(values, np.sort(values))
        and abs(values[0]) < 1e-9
    )


def test_weak_threads_between_groups_are_cut():
    W, group = pieces([5, 9], between=0.05)
    Z, values = coordinates(W, 2)
    near = Z @ Z.T
    assert (
        near[group[:, None] == group].min()
        > 0.95
        > 0.5
        > near[group[:, None] != group].max()
    )
    assert 0 < values[1] < 0.2


def test_a_ring_in_a_ring_is_told_apart():
    angle = np.concatenate([np.arange(30) * np.pi / 15, np.arange(60) * np.pi / 30])
    group = np.repeat([0, 1], [30, 60])
    X = np.where(group, 5.0, 2.0)[:, None] * np.column_stack(
        [np.cos(angle), np.sin(angle)]
    )
    assert same_groups(spectral_clustering(X, 2, 0.5), group)


def test_three_heaps_and_a_new_order_of_the_points():
    rng = np.random.default_rng(1)
    group = rng.permutation(np.repeat([0, 1, 2], 15))
    X = 8 * np.array([[0, 0], [1, 0], [0, 1]])[group] + rng.normal(size=(45, 2))
    assert same_groups(spectral_clustering(X, 3, 1.0), group)


def test_the_threads_stay_as_they_are():
    X = np.array([[0.0], [1.0], [3.0]])
    W = threads(X, 1.0)
    copy = W.copy()
    coordinates(W, 2)
    assert np.array_equal(W, copy) and X.tolist() == [[0], [1], [3]]
