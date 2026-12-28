import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
svm_objective, support = _module.svm_objective, _module.support


def test_two_dimensions_by_hand():
    # Scores 2 - 1 + 0.5 = 1.5 and -1 - 2 + 0.5 = -2.5 and 0.5. Margins 1.5, 2.5, -0.5.
    X, y, w = (
        np.array([[1.0, 1], [-0.5, 2], [0, 0]]),
        np.array([1, -1, -1]),
        np.array([2.0, -1.0]),
    )
    got = svm_objective(X, y, w, 0.5, 0.0)
    assert isinstance(got, float) and np.isclose(got, 1.5 / 3)


def test_the_penalty_leaves_out_the_shift():
    X, y = np.array([[100.0, 0.0]]), np.array([1])
    # No loss is left, only 0.4 / 2 * (3^2 + 4^2).
    assert np.isclose(svm_objective(X, y, np.array([3.0, 4.0]), 1000.0, 0.4), 5)


def test_a_large_margin_does_not_pay_for_others():
    X, y = np.array([[100.0], [-1.0]]), np.array([1, 1])
    assert np.isclose(svm_objective(X, y, np.array([1.0]), 0.0, 0.0), 1)


def test_a_random_problem_against_a_loop():
    rng = np.random.default_rng(0)
    X, y, w = rng.normal(size=(30, 4)), rng.choice([-1, 1], size=30), rng.normal(size=4)
    loss = 0.0
    for i in range(30):
        loss += max(0.0, 1 - y[i] * (sum(X[i, j] * w[j] for j in range(4)) + 0.3))
    assert np.isclose(
        svm_objective(X, y, w, 0.3, 0.5), 0.25 * np.sum(w * w) + loss / 30
    )


def test_who_holds_the_street():
    X, y = (
        np.array([[3.0], [1.0], [0.5], [1.0], [-1.0], [-7.0]]),
        np.array([1, 1, 1, -1, -1, -1]),
    )
    got = support(X, y, np.array([1.0]), 0.0)
    assert got.tolist() == [1, 2, 3, 4] and np.issubdtype(got.dtype, np.integer)


def test_an_edge_that_is_missed_by_rounding():
    # 0.1 * 3 + 0.7 is 1 on paper and a hair more or less as a float.
    X, y = np.array([[3.0], [-17.0]]), np.array([1, -1])
    assert support(X, y, np.array([0.1]), 0.7).tolist() == [0, 1]
    assert support(X, y, np.array([0.1 + 1e-6]), 0.7).tolist() == []


def test_examples_far_away_have_no_influence():
    rng = np.random.default_rng(1)
    X, y, w = (
        rng.normal(size=(40, 3)) * 2,
        rng.choice([-1, 1], size=40),
        rng.normal(size=3),
    )
    keep = support(X, y, w, 0.1)
    assert 0 < len(keep) < 40
    # The sum of the losses is the same without them.
    want = len(keep) * svm_objective(X[keep], y[keep], w, 0.1, 0.0)
    assert np.isclose(40 * svm_objective(X, y, w, 0.1, 0.0), want)


def test_labels_of_another_kind_are_refused():
    X, w = np.ones((2, 1)), np.ones(1)
    for labels in ([0, 1], [1, 2]):
        with pytest.raises(ValueError):
            svm_objective(X, np.array(labels), w, 0.0, 0.1)
        with pytest.raises(ValueError):
            support(X, np.array(labels), w, 0.0)


def test_labels_as_floats_are_fine():
    X, y = np.array([[2.0], [0.5]]), np.array([1.0, -1.0])
    assert np.isclose(svm_objective(X, y, np.array([1.0]), 0.0, 0.0), 0.75)
