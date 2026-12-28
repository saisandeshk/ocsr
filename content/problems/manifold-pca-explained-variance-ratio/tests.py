import numpy as np
import pytest
from _load import load_solution

explained_variance_ratio = load_solution(__file__).explained_variance_ratio


def test_a_cross_with_a_long_and_a_short_arm():
    # The squares along the axes are 2 * 9 and 2 * 1.
    X = np.array([[3.0, 0.0], [-3.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
    assert np.allclose(explained_variance_ratio(X), [0.9, 0.1])


def test_points_on_a_line_need_one_direction():
    t = np.linspace(-1, 1, 9)
    assert np.allclose(
        explained_variance_ratio(np.column_stack([t, 5 * t, -2 * t])),
        [1, 0, 0],
        atol=1e-12,
    )


def test_it_does_not_matter_where_the_data_lie():
    X = np.random.default_rng(0).normal(size=(30, 3)) * [3, 2, 1]
    assert np.allclose(
        explained_variance_ratio(X), explained_variance_ratio(X + [1000, -500, 7])
    )


def test_the_unit_of_all_features_together_does_not_matter():
    X = np.random.default_rng(1).normal(size=(30, 3)) * [3, 2, 1]
    assert np.allclose(explained_variance_ratio(X), explained_variance_ratio(X * 1000))


def test_they_are_sorted_and_add_up_to_1():
    got = explained_variance_ratio(np.random.default_rng(2).normal(size=(40, 6)))
    assert np.isclose(got.sum(), 1) and (np.diff(got) <= 0).all() and (got >= 0).all()


def test_they_are_the_variances_after_turning_the_axes():
    X = np.random.default_rng(3).normal(size=(50, 4)) * [4, 3, 2, 1]
    eigenvalues = np.linalg.eigvalsh(np.cov(X, rowvar=False))[::-1]
    assert np.allclose(
        explained_variance_ratio(X), eigenvalues / X.var(axis=0, ddof=1).sum()
    )


def test_fewer_rows_than_features():
    got = explained_variance_ratio(np.random.default_rng(4).normal(size=(3, 8)))
    assert got.shape == (3,) and np.isclose(got[2], 0, atol=1e-12)


def test_rows_that_are_all_the_same():
    with np.errstate(all="raise"):
        assert np.array_equal(explained_variance_ratio(np.full((5, 3), 2.0)), [0, 0, 0])


def test_a_single_row_is_an_error():
    with pytest.raises(ValueError):
        explained_variance_ratio(np.array([[1.0, 2.0]]))


def test_the_data_are_left_as_they_were():
    X = np.array([[1.0, 2.0], [3.0, 5.0]])
    explained_variance_ratio(X)
    assert np.array_equal(X, [[1.0, 2.0], [3.0, 5.0]])
