import numpy as np

from _load import load_solution

_module = load_solution(__file__)
descend = _module.descend
rates = _module.rates


def valley(N, seed=0):
    B = np.random.default_rng(seed).normal(size=(N, N))
    return B @ B.T + 0.2 * np.eye(N)


def test_a_parabola_by_hand():
    # The slope of x^2 is 2x, so each step with the rate 1/4 halves x.
    path = descend(lambda x: 2 * x, np.array([8.0]), 0.25, 3)
    assert np.allclose(path, [[8], [4], [2], [1]])


def test_the_path_begins_at_the_start():
    x = np.array([3.0, -1.0, 2.0])
    path = descend(lambda x: x, x, 0.1, 5)
    assert path.shape == (6, 3) and np.allclose(path[0], x)
    assert np.allclose(descend(lambda x: x, x, 0.1, 0), [x])


def test_each_step_uses_the_slope_where_it_stands():
    grad = lambda x: np.array([4 * x[0] ** 3, np.cos(x[1])])
    path = descend(grad, np.array([1.0, 0.5]), 0.05, 6)
    for here, after in zip(path, path[1:]):
        assert np.allclose(after, here - 0.05 * grad(here))


def test_the_rates_of_a_matrix_with_known_eigenvalues():
    # The eigenvalues are 1 and 3.
    limit, best = rates(np.array([[2.0, 1.0], [1.0, 2.0]]))
    assert np.isclose(limit, 2 / 3) and np.isclose(best, 0.5)
    assert isinstance(limit, float) and isinstance(best, float)


def test_below_the_limit_it_arrives_and_above_it_explodes():
    for seed in range(4):
        H = valley(3, seed=seed)
        start = np.random.default_rng(seed).normal(size=3)
        limit, _ = rates(H)
        size = lambda rate: np.linalg.norm(
            descend(lambda x: H @ x, start, rate, 3000)[-1]
        )
        assert size(0.98 * limit) < 1e-3 and size(1.02 * limit) > 1e3, seed


def test_no_other_rate_is_faster_in_the_worst_direction():
    H = valley(4, seed=7)
    curvature = np.linalg.eigvalsh(H)
    worst = lambda rate: np.abs(1 - rate * curvature).max()
    best = rates(H)[1]
    assert all(worst(best) < worst(best * f) for f in (0.5, 0.9, 0.99, 1.01, 1.1))


def test_whole_numbers_and_an_unchanged_start():
    x = np.array([4, 2])
    path = descend(lambda x: x, x, 0.5, 2)
    assert np.allclose(path, [[4, 2], [2, 1], [1, 0.5]]) and x.tolist() == [4, 2]
