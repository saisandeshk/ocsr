import numpy as np

from _load import load_solution

mod = load_solution(__file__)
sample, embed = mod.sample, mod.embed


def random_graph(N, D, seed):
    rng = np.random.default_rng(seed)
    A = np.triu(rng.random((N, N)) < 0.4, 1) | np.eye(N, k=1, dtype=bool)
    A = A | A.T
    X = rng.normal(size=(N, D))
    return A, X, lambda v: X[v], lambda v: np.flatnonzero(A[v])


def test_a_sample_has_no_repetitions():
    options, rng = np.array([3, 8, 9, 20, 41, 57]), np.random.default_rng(0)
    for _ in range(50):
        got = sample(options, 4, rng)
        assert len(got) == len(set(got)) == 4 and set(got) <= set(options)
    assert (
        sorted(sample(options, 6, rng))
        == sorted(sample(options, 9, rng))
        == list(options)
    )
    assert len(sample(np.array([], dtype=int), 3, rng)) == 0


def test_every_neighbor_is_equally_likely():
    rng, seen = np.random.default_rng(1), np.zeros(8)
    for _ in range(8000):
        seen[sample(np.arange(8), 2, rng)] += 1
    assert np.allclose(seen / 8000, 2 / 8, atol=0.03)


def test_one_layer_by_hand():
    X = np.array([[1.0], [10.0], [20.0]])
    near = [np.array([1, 2]), np.array([0]), np.array([0])]
    W = np.array([[1.0, 2.0, -1.0], [3.0, -1.0, 0.0]])
    got = embed(
        0, lambda v: X[v], lambda v: near[v], [W], [5], np.random.default_rng(0)
    )
    assert np.allclose(got, [1 + 45, 0, 0])


def test_with_large_samples_it_is_a_pass_over_the_whole_graph():
    A, X, features, neighbors = random_graph(9, 3, 2)
    rng = np.random.default_rng(3)
    weights, H = (
        [rng.normal(size=(6, 4)), rng.normal(size=(8, 5)), rng.normal(size=(10, 2))],
        X,
    )
    for W in weights:
        around = np.array([H[A[v]].mean(axis=0) for v in range(9)])
        H = np.maximum(np.concatenate([H, around], axis=1) @ W, 0)
    got = [embed(v, features, neighbors, weights, [9, 9, 9], rng) for v in range(9)]
    assert np.allclose(got, H)


def test_a_node_without_neighbors_has_only_itself():
    alone = lambda v: np.array([], dtype=int)
    W = np.concatenate([np.eye(2), 7 * np.eye(2)])
    got = embed(
        4,
        lambda v: np.array([2.0, 3.0]),
        alone,
        [W, W],
        [3, 3],
        np.random.default_rng(0),
    )
    assert np.allclose(got, [2, 3])


def test_without_layers_the_features_stay_as_they_are():
    got = embed(
        5,
        lambda v: np.array([-1.0, v]),
        lambda v: np.arange(3),
        [],
        [],
        np.random.default_rng(0),
    )
    assert np.array_equal(got, [-1, 5])


def test_the_size_of_each_layer_is_its_own():
    # The last layer asks 2 of 1,000 neighbors, the first layer 6.
    # The children of v are 1000 v + 1, 1000 v + 2, ...
    read = []
    features = lambda v: read.append(v) or np.array([float(v)])
    neighbors = lambda v: v * 1000 + 1 + np.arange(1000)
    W = np.ones((2, 1))
    embed(1, features, neighbors, [W, W], [6, 2], np.random.default_rng(4))
    grandchildren = {v for v in read if v > 2000}
    assert (
        len(grandchildren) == 12 and len({(v - 1) // 1000 for v in grandchildren}) == 2
    )
    assert len(read) <= 3 * 7


def test_a_small_sample_is_right_on_average():
    X = np.arange(50.0)[:, None]
    W, rng = np.array([[0.0], [1.0]]), np.random.default_rng(5)
    got = [
        embed(0, lambda v: X[v], lambda v: np.arange(1, 50), [W], [4], rng)[0]
        for _ in range(3000)
    ]
    assert abs(np.mean(got) - 25) < 1 and 5 < np.std(got) < 9
