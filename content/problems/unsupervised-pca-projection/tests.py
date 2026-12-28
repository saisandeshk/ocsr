import numpy as np

from _load import load_solution

_module = load_solution(__file__)
pca_fit = _module.pca_fit
pca_transform = _module.pca_transform


def cloud(N=60, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, 4)) * [5, 3, 1, 0.2] @ np.linalg.qr(
        rng.normal(size=(4, 4))
    )[0] + [10, -20, 5, 0]


def test_points_on_a_slanted_line():
    model = pca_fit(np.array([[3.0, 4.0], [6.0, 8.0], [9.0, 12.0]]), 1)
    assert np.allclose(model["mean"], [6, 8]) and np.allclose(
        model["components"], [[0.6, 0.8]]
    )
    # The points are 5 apart on the line.
    assert np.allclose(model["explained_variance"], [25.0])


def test_the_directions_have_length_1_and_right_angles():
    V = pca_fit(cloud(), 3)["components"]
    assert V.shape == (3, 4) and np.allclose(V @ V.T, np.eye(3))


def test_the_variances_are_those_of_the_coordinates():
    X = cloud()
    model = pca_fit(X, 4)
    assert np.allclose(
        pca_transform(model, X).var(axis=0, ddof=1), model["explained_variance"]
    )
    assert (np.diff(model["explained_variance"]) < 0).all()


def test_no_other_direction_has_more_variance():
    X = cloud(seed=1)
    most = pca_fit(X, 1)["explained_variance"][0]
    v = np.random.default_rng(0).normal(size=(500, 4))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    assert (X @ v.T).var(axis=0, ddof=1).max() <= most + 1e-9


def test_the_coordinates_have_nothing_to_do_with_each_other():
    X = cloud(seed=2)
    Z = pca_transform(pca_fit(X, 4), X)
    together = np.cov(Z, rowvar=False)
    assert np.allclose(together, np.diag(np.diag(together)), atol=1e-9)


def test_the_largest_number_of_a_direction_is_positive():
    for seed in range(6):
        V = pca_fit(cloud(seed=seed), 4)["components"]
        assert (V[np.arange(4), np.abs(V).argmax(axis=1)] > 0).all()


def test_all_directions_together_lose_nothing():
    X = cloud(seed=3)
    model = pca_fit(X, 4)
    assert np.allclose(pca_transform(model, X) @ model["components"] + model["mean"], X)


def test_new_rows_are_measured_from_the_learned_mean():
    model = pca_fit(np.array([[0.0, 1.0], [2.0, 1.0], [4.0, 1.0]]), 1)
    assert np.allclose(pca_transform(model, np.array([[10.0, 1.0]])), [[8.0]])


def test_more_features_than_rows():
    X = np.random.default_rng(4).normal(size=(3, 10))
    model = pca_fit(X, 2)
    assert model["components"].shape == (2, 10) and pca_transform(model, X).shape == (
        3,
        2,
    )


def test_the_data_are_left_as_they_were():
    X = cloud()
    before = X.copy()
    pca_transform(pca_fit(X, 2), X)
    assert np.array_equal(X, before)
