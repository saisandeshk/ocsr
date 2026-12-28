import numpy as np

from _load import load_solution

first_direction = load_solution(__file__).first_direction


def cloud(N, D, seed=0):
    """Points with a spread of its own in each direction, away from zero."""
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, D)) * np.arange(1, D + 1) @ rng.normal(size=(D, D))
        + rng.normal(size=D) * 5
    )


def test_points_along_an_axis():
    X = np.array([[5.0, 1.0], [5.0, 2.0], [5.0, 9.0]])
    assert np.allclose(first_direction(X), [0, 1])


def test_without_the_mean_it_points_to_the_middle():
    X = np.array([[100.0, 1.0], [100.0, -1.0], [100.0, 0.0]])
    assert np.allclose(first_direction(X, center=False), [1, 0], atol=1e-3)
    assert np.allclose(first_direction(X), [0, 1])


def test_moving_all_points_changes_nothing():
    X = cloud(30, 4)
    assert np.allclose(
        first_direction(X), first_direction(X + np.array([100.0, -50.0, 3.0, 0.0]))
    )


def test_no_other_direction_has_a_larger_spread():
    X = cloud(25, 3, seed=1)
    v = first_direction(X)
    assert v.shape == (3,) and np.isclose(np.linalg.norm(v), 1)
    others = np.random.default_rng(2).normal(size=(3, 1000))
    others /= np.linalg.norm(others, axis=0)
    assert np.var(X @ v) >= np.var(X @ others, axis=0).max()
    raw = first_direction(X, center=False)
    assert np.sum((X @ raw) ** 2) >= np.sum((X @ others) ** 2, axis=0).max()


def test_agrees_with_the_singular_vectors():
    for center in (True, False):
        X = cloud(12, 5, seed=3)
        Z = X - X.mean(axis=0) if center else X
        want = np.linalg.svd(Z)[2][0]
        assert np.isclose(abs(first_direction(X, center=center) @ want), 1)


def test_the_largest_entry_is_positive():
    for seed in range(20):
        v = first_direction(cloud(15, 3, seed=seed))
        assert v[np.abs(v).argmax()] > 0, seed
    t = np.arange(5.0)
    r = 0.5**0.5
    assert np.allclose(first_direction(np.column_stack([-t, t])), [r, -r])


def test_whole_numbers_and_an_unchanged_table():
    X = np.array([[1, 7], [2, 7], [3, 7]])
    assert np.allclose(first_direction(X), [1, 0]) and X.tolist() == [
        [1, 7],
        [2, 7],
        [3, 7],
    ]
