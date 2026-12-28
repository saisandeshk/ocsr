import numpy as np

from _load import load_solution

_module = load_solution(__file__)
slope = _module.slope
lowest = _module.lowest


def bowl(N, seed=0):
    rng = np.random.default_rng(seed)
    B, C = rng.normal(size=(2, N, N))
    return B @ B.T + np.eye(N) + C - C.T, rng.normal(size=N)


def value(A, b, x):
    return x @ A @ x / 2 + b @ x


def test_one_input_is_the_rule_from_school():
    # 3x^2 / 2 - 6x has the slope 3x - 6.
    A, b = np.array([[3.0]]), np.array([-6.0])
    assert np.allclose(slope(A, b, np.array([5.0])), [9]) and np.allclose(
        lowest(A, b), [2]
    )


def test_a_symmetric_matrix_by_hand():
    A, b = np.array([[2.0, 1.0], [1.0, 4.0]]), np.array([1.0, -1.0])
    assert np.allclose(slope(A, b, np.array([1.0, 2.0])), [5, 8])


def test_a_matrix_that_is_not_symmetric():
    # x1^2 + 3 x1 x2 + 5 x2^2 has the slopes 2 x1 + 3 x2 and 3 x1 + 10 x2.
    A, b = np.array([[2.0, 6.0], [0.0, 10.0]]), np.zeros(2)
    assert np.allclose(slope(A, b, np.array([1.0, 1.0])), [5, 13])
    assert np.allclose(slope(A.T, b, np.array([1.0, 1.0])), [5, 13])


def test_the_slope_agrees_with_differences():
    A, b = bowl(4, seed=1)
    x, e = np.random.default_rng(2).normal(size=4), 1e-5 * np.eye(4)
    want = [(value(A, b, x + h) - value(A, b, x - h)) / 2e-5 for h in e]
    assert np.allclose(slope(A, b, x), want)


def test_no_other_point_is_lower():
    for seed in range(5):
        A, b = bowl(3, seed=seed)
        best = lowest(A, b)
        assert best.shape == (3,)
        for h in np.random.default_rng(seed).normal(size=(50, 3)):
            assert value(A, b, best + 0.01 * h) > value(A, b, best)


def test_the_slope_at_the_lowest_point_is_zero():
    A, b = bowl(6, seed=3)
    assert np.allclose(slope(A, b, lowest(A, b)), 0)


def test_nothing_is_changed():
    A, b = np.array([[2, 1], [0, 2]]), np.array([1, 1])
    lowest(A, b)
    slope(A, b, np.array([1, 0]))
    assert A.tolist() == [[2, 1], [0, 2]] and b.tolist() == [1, 1]
