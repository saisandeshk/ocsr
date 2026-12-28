import numpy as np

from _load import load_solution

_module = load_solution(__file__)
one_hot = _module.one_hot
gaps = _module.gaps
rescale = _module.rescale


def test_a_1_in_the_column_of_the_label():
    got = one_hot(np.array([2, 0]), 4)
    assert got.tolist() == [[0, 0, 1, 0], [1, 0, 0, 0]] and got.dtype == float


def test_a_class_that_never_comes_up_has_a_column():
    assert one_hot(np.array([0, 0]), 3).shape == (2, 3) and one_hot(
        np.array([], dtype=int), 3
    ).shape == (0, 3)


def test_as_many_labels_as_classes():
    assert one_hot(np.array([1, 2, 0]), 3).tolist() == [[0, 1, 0], [0, 0, 1], [1, 0, 0]]


def test_the_nearest_time():
    assert np.allclose(
        gaps(np.array([1.0, 7.5, 5.0]), np.array([9.0, 0.0, 5.0])), [1, 1.5, 0]
    )


def test_the_two_arrays_play_different_parts():
    a, b = np.array([0.0, 10.0]), np.array([1.0, 2.0, 30.0])
    assert np.allclose(gaps(a, b), [1, 8]) and np.allclose(gaps(b, a), [1, 2, 20])


def test_gaps_agree_with_a_slow_search():
    rng = np.random.default_rng(0)
    a, b = rng.uniform(0, 100, 40), rng.uniform(0, 100, 7)
    assert np.allclose(gaps(a, b), [min(abs(x - y) for y in b) for x in a])


def test_each_column_runs_from_0_to_1():
    X = np.array([[1.0, -5.0], [3.0, 5.0], [2.0, 0.0]])
    assert np.allclose(rescale(X), [[0, 0], [1, 1], [0.5, 0.5]])


def test_as_many_rows_as_columns_are_still_columns():
    X = np.array([[0.0, 100.0], [4.0, 300.0]])
    assert np.allclose(rescale(X), [[0, 0], [1, 1]])


def test_a_column_with_equal_values():
    with np.errstate(all="raise"):
        assert np.allclose(
            rescale(np.array([[7.0, 1.0], [7.0, 2.0]])), [[0, 0], [0, 1]]
        )


def test_nothing_that_was_passed_in_is_changed():
    X, labels, a = np.array([[1.0], [3.0]]), np.array([1, 0]), np.array([1.0, 2.0])
    rescale(X), one_hot(labels, 2), gaps(a, a)
    assert (
        X.tolist() == [[1.0], [3.0]]
        and labels.tolist() == [1, 0]
        and a.tolist() == [1.0, 2.0]
    )
