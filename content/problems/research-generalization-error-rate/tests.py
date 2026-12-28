import numpy as np

from _load import load_solution

mod = load_solution(__file__)
nearest_label, gap = mod.nearest_label, mod.generalization_gap


def test_the_nearest_row_gives_its_label():
    X, y = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 5.0]]), np.array([7, 8, 9])
    assert nearest_label(
        X, y, np.array([[1.0, 1.0], [9.0, -3.0], [1.0, 4.0], [4.9, 0.0]])
    ).tolist() == [7, 8, 9, 7]


def test_all_features_count():
    X = np.array([[0.0, 0.0, 3.0], [1.0, 1.0, 1.0]])
    assert nearest_label(X, np.array([0, 1]), np.zeros((1, 3))).tolist() == [1]


def test_the_first_of_equally_near_rows_counts():
    X = np.array([[1.0], [-1.0], [1.0]])
    assert nearest_label(X, np.array([5, 6, 7]), np.array([[0.0], [1.0]])).tolist() == [
        5,
        5,
    ]


def test_labels_may_be_words():
    assert nearest_label(
        np.array([[0.0], [9.0]]), np.array(["a", "b"]), np.array([[8.0]])
    ).tolist() == ["b"]


def test_training_rows_are_always_known():
    rng = np.random.default_rng(0)
    X, y = rng.normal(size=(150, 3)), rng.integers(0, 10, 150)
    assert np.array_equal(nearest_label(X, y, X), y)


def test_the_gap_is_new_minus_training():
    X, y = np.array([[0.0], [0.0], [5.0]]), np.array([1, 2, 3])
    # Of the training rows, the second is wrong. Of the four new ones, one is wrong.
    got = gap(X, y, np.array([[0.1], [6.0], [5.5], [0.2]]), np.array([1, 3, 3, 2]))
    assert np.isclose(got, 1 / 4 - 1 / 3) and isinstance(got, float)


def test_random_labels_give_the_largest_gap():
    rng = np.random.default_rng(1)
    X, X_new = rng.normal(size=(2, 500, 2))
    y, y_new = rng.integers(0, 4, (2, 500))
    assert abs(gap(X, y, X_new, y_new) - 0.75) < 0.08


def test_real_groups_give_a_small_gap():
    rng = np.random.default_rng(2)
    y, y_new = rng.integers(0, 3, (2, 300))
    X, X_new = (rng.normal(size=(300, 2)) + 6 * t[:, None] for t in (y, y_new))
    assert gap(X, y, X_new, y_new) < 0.03
