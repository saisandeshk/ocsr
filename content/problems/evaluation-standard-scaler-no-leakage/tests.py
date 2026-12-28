import numpy as np

from _load import load_solution

standard_scale_no_leakage = load_solution(__file__).standard_scale_no_leakage


def test_the_training_rows_lie_around_0():
    X = np.random.default_rng(0).normal(size=(50, 3)) * [1, 100, 0.01] + [5, -300, 0]
    train, _ = standard_scale_no_leakage(X, X[:1])
    assert np.allclose(train.mean(axis=0), 0) and np.allclose(train.std(axis=0), 1)


def test_the_test_rows_use_what_the_training_has_learned():
    # The mean is 2 and the standard deviation 1.
    _, test = standard_scale_no_leakage(
        np.array([[1.0], [3.0]]), np.array([[2.0], [7.0], [0.0]])
    )
    assert np.allclose(test, [[0], [5], [-2]])


def test_the_test_rows_have_no_say():
    rng = np.random.default_rng(1)
    X, a = rng.normal(size=(20, 2)), rng.normal(size=(5, 2))
    first, _ = standard_scale_no_leakage(X, a)
    second, _ = standard_scale_no_leakage(X, a + 1000)
    assert np.array_equal(first, second)


def test_a_single_test_row_stays_where_it_is():
    train = np.array([[1.0, 10.0], [3.0, 10.0], [5.0, 10.0]])
    _, test = standard_scale_no_leakage(train, np.array([[9.0, 12.0]]))
    assert np.allclose(test, [[6 / np.sqrt(8 / 3), 2]])


def test_a_column_with_equal_values():
    with np.errstate(all="raise"):
        train, test = standard_scale_no_leakage(
            np.full((10, 1), 0.1), np.array([[0.1], [1.1]])
        )
    assert np.allclose(train, 0) and np.allclose(test, [[0], [1]])


def test_whole_numbers_are_taken_too():
    train, _ = standard_scale_no_leakage(np.array([[1], [2], [6]]), np.array([[3]]))
    assert np.isclose(train.std(), 1) and np.isclose(train[0, 0], -2 / np.sqrt(14 / 3))


def test_the_tables_are_left_as_they_were():
    a, b = np.array([[1.0], [3.0]]), np.array([[5.0]])
    standard_scale_no_leakage(a, b)
    assert a.tolist() == [[1.0], [3.0]] and b.tolist() == [[5.0]]
