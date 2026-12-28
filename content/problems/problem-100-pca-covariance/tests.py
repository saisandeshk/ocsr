import numpy as np

from _load import load_solution

_module = load_solution(__file__)
covariance = _module.covariance
risk = _module.risk


def some(N, D, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, D)) @ rng.normal(size=(D, D)) + 10 * rng.normal(size=D)


def test_two_columns_by_hand():
    # Around their means: (-1, 0, 1) and (-2, 0, 2).
    C = covariance(np.array([[1.0, 3.0], [2.0, 5.0], [3.0, 7.0]]))
    assert np.allclose(C, [[1, 2], [2, 4]])


def test_a_row_and_a_column_for_each_feature():
    assert covariance(some(9, 4)).shape == (4, 4) and covariance(some(2, 5)).shape == (
        5,
        5,
    )


def test_agrees_with_numpy():
    for N, D in ((2, 3), (10, 2), (50, 6)):
        X = some(N, D, seed=N)
        assert np.allclose(covariance(X), np.cov(X, rowvar=False)), (N, D)


def test_the_risk_of_one_thing_alone():
    C = np.array([[9.0, 1.0], [1.0, 4.0]])
    got = risk(C, np.array([0.0, 1.0]))
    assert got == 2 and isinstance(got, float)


def test_the_risk_of_any_mix_agrees_with_the_days():
    X = some(40, 3, seed=1)
    C = covariance(X)
    for w in np.random.default_rng(2).normal(size=(20, 3)):
        assert np.isclose(risk(C, w), np.std(X @ w, ddof=1))


def test_against_each_other_the_risk_is_gone():
    gains = np.random.default_rng(3).normal(size=30)
    C = covariance(np.column_stack([gains, -gains]))
    for share in (0.5, 0.1):
        assert np.isclose(risk(C, np.array([share, share])), 0, atol=1e-8)


def test_a_variance_a_hair_below_zero():
    assert risk(np.array([[-1e-18]]), np.array([1.0])) == 0


def test_whole_numbers_and_unchanged_inputs():
    X, w = np.array([[1, 2], [3, 6]]), np.array([1, 1])
    C = covariance(X)
    before = C.copy()
    assert np.allclose(C, [[2, 4], [4, 8]]) and np.isclose(risk(C, w), 18**0.5)
    assert (
        X.tolist() == [[1, 2], [3, 6]]
        and w.tolist() == [1, 1]
        and np.array_equal(C, before)
    )
