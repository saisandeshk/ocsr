import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
oblique_gain, best_direction = mod.oblique_gain, mod.best_direction


def test_a_diagonal_question_separates_what_no_column_can():
    X = np.array([[0.0, 3.0], [3.0, 0.0], [2.0, 2.0], [4.0, 1.0], [1.0, 4.0]])
    y = np.array([0, 0, 1, 1, 1])
    got = oblique_gain(X, y, np.array([1.0, 1.0]), 3.5)
    assert got == pytest.approx(0.48) and type(got) is float


def test_a_value_at_the_threshold_goes_to_the_left():
    X, y = np.array([[1.0, 1.0], [2.0, 1.0]]), np.array([0, 1])
    assert oblique_gain(X, y, np.array([1.0, 1.0]), 2.0) == pytest.approx(0.5)
    assert oblique_gain(X, y, np.array([1.0, 1.0]), 1.9) == pytest.approx(0.0)


def test_the_same_question_with_other_units():
    rng = np.random.default_rng(0)
    X, w = rng.normal(size=(30, 3)), rng.normal(size=3)
    y = rng.integers(0, 2, size=30)
    assert oblique_gain(X, y, w, 0.3) == pytest.approx(
        oblique_gain(X, y, 1000 * w, 300)
    )


def test_the_best_of_three_directions():
    X = np.array([[0.0, 3.0], [3.0, 0.0], [2.0, 2.0], [4.0, 1.0], [1.0, 4.0]])
    y = np.array([0, 0, 1, 1, 1])
    w, threshold, gain = best_direction(
        X, y, np.array([[1.0, 0.0], [0.0, 1.0], [2.0, 2.0]])
    )
    assert (
        w.tolist() == [2, 2]
        and threshold == pytest.approx(7.0)
        and gain == pytest.approx(0.48)
    )


def test_no_direction_and_no_threshold_is_better():
    rng = np.random.default_rng(1)
    X, y, directions = (
        rng.normal(size=(20, 3)),
        rng.integers(0, 2, size=20),
        rng.normal(size=(15, 3)),
    )
    w, threshold, gain = best_direction(X, y, directions)
    most = max(oblique_gain(X, y, d, t) for d in directions for t in X @ d)
    assert gain == pytest.approx(most) and oblique_gain(
        X, y, w, threshold
    ) == pytest.approx(gain)
    assert any(np.array_equal(w, d) for d in directions)


def test_of_equal_directions_the_first_wins():
    X, y = np.array([[0.0, 0.0], [1.0, 5.0]]), np.array([0, 1])
    assert best_direction(X, y, np.array([[0.0, 1.0], [1.0, 0.0]]))[0].tolist() == [
        0,
        1,
    ]


def test_if_nothing_can_be_gained_there_is_no_question():
    X = np.random.default_rng(2).normal(size=(6, 2))
    assert best_direction(X, np.ones(6, dtype=int), np.eye(2)) is None


def test_a_slanted_question_beats_the_staircase_on_new_rows():
    rng = np.random.default_rng(3)
    X, X_new = rng.random((150, 2)), rng.random((2000, 2))
    y, y_new = ((A[:, 0] - A[:, 1] > 0).astype(int) for A in (X, X_new))
    w, threshold, _ = best_direction(X, y, rng.normal(size=(300, 2)))
    right = np.mean((X_new @ w <= threshold) == (y_new == 0))
    assert max(right, 1 - right) > 0.97


def test_what_is_passed_in_stays():
    X, y, directions = np.array([[0.0, 1.0], [2.0, 0.0]]), np.array([0, 1]), np.eye(2)
    w = best_direction(X, y, directions)[0]
    w *= 9
    assert directions.tolist() == [[1, 0], [0, 1]] and X.tolist() == [[0, 1], [2, 0]]
