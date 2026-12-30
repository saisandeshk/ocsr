import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
s3vm_objective, best_line = mod.s3vm_objective, mod.best_line
NONE = np.zeros((0, 1))


def test_all_three_terms_by_hand():
    # f = 2 x - 1. Labeled: x = 0 as -1 has 1, no loss; x = 0.5 as 1 has 0, loss 1.
    # Unlabeled at 0.75: 0.5.
    args = (
        np.array([[0.0], [0.5]]),
        np.array([-1, 1]),
        np.array([[0.75], [5.0], [-5.0]]),
    )
    got = s3vm_objective(np.array([2.0]), -1.0, *args, C=3.0, C_u=10.0)
    assert got == pytest.approx(2 + 3 * 1 + 10 * 0.5) and type(got) is float


def test_the_side_of_an_unlabeled_point_does_not_matter():
    X_l, y_l = np.array([[3.0]]), np.array([1])
    for x in (0.2, -0.2):
        got = s3vm_objective(np.array([1.0]), 0.0, X_l, y_l, np.array([[x]]), 1.0, 1.0)
        assert got == pytest.approx(0.5 + 0.8)


def test_without_unlabeled_points_it_is_the_ordinary_machine():
    rng = np.random.default_rng(0)
    X, y, w = (
        rng.normal(size=(9, 4)),
        np.array([1, -1, 1, 1, -1, -1, 1, -1, 1]),
        rng.normal(size=4),
    )
    want = 0.5 * sum(w**2) + 0.7 * sum(
        max(0, 1 - t * (x @ w + 0.3)) for x, t in zip(X, y)
    )
    assert s3vm_objective(w, 0.3, X, y, np.zeros((0, 4)), 0.7, 5.0) == pytest.approx(
        want
    )


def test_other_labels_are_refused():
    with pytest.raises(ValueError):
        s3vm_objective(
            np.ones(1), 0.0, np.ones((2, 1)), np.array([0, 1]), NONE, 1.0, 1.0
        )


def test_the_line_with_the_smallest_value_wins():
    X_l, y_l, X_u = (
        np.array([[-2.0], [2.0]]),
        np.array([-1, 1]),
        np.array([[-0.5], [0.0], [1.5], [2.5]]),
    )
    lines = [(np.array([1.0]), b) for b in (0.0, -0.75, 1.0)]
    values = [s3vm_objective(w, b, X_l, y_l, X_u, 1.0, 1.0) for w, b in lines]
    got = best_line(lines, X_l, y_l, X_u, 1.0, 1.0)
    assert got == int(np.argmin(values)) and type(got) is int
    assert best_line(lines + lines, X_l, y_l, X_u, 1.0, 1.0) == got


def test_out_of_balance_lines_may_not_win():
    X_l, y_l = np.array([[-1.0], [1.0]]), np.array([-1, 1])
    X_u = np.concatenate([np.linspace(-1.5, -0.5, 20), np.linspace(0.5, 1.5, 20)])[
        :, None
    ]
    lines = [(np.array([0.1]), 1.2), (np.array([1.5]), 0.0)]
    assert (
        best_line(lines, X_l, y_l, X_u, 1.0, 5.0) == 0
        and best_line(lines, X_l, y_l, X_u, 1.0, 5.0, balance=0.2) == 1
    )


def test_the_balance_compares_with_the_labels():
    # Three of four labels are 1, and so three of four points should
    # be on the positive side.
    X_l, y_l = np.array([[-1.0], [1.0], [2.0], [3.0]]), np.array([-1, 1, 1, 1])
    X_u = np.array([[-2.0], [2.0], [4.0], [6.0]])
    lines = [(np.array([5.0]), -15.0), (np.array([5.0]), 0.0)]
    assert best_line(lines, X_l, y_l, X_u, 0.0, 0.0, balance=0.05) == 1
    assert best_line(lines, X_l, y_l, X_u, 0.0, 0.0, balance=0) == 1
    with pytest.raises(ValueError):
        best_line(lines[:1], X_l, y_l, X_u, 0.0, 0.0, balance=0.05)


def test_the_border_moves_into_the_gap():
    rng = np.random.default_rng(1)
    truth = np.arange(100) % 2 * 2 - 1
    X_u = rng.normal(size=(100, 2)) * [0.4, 2] + truth[:, None] * [2, 0]
    X_l, y_l = np.array([[-2.0, -4.0], [2.0, 4.0]]), np.array([-1, 1])
    lines = [
        (np.array([np.cos(a), np.sin(a)]) * s, 0.0)
        for a in np.linspace(0, np.pi, 19)
        for s in (0.25, 1.0)
    ]
    right = []
    for C_u in (0.0, 0.5):
        w, b = lines[best_line(lines, X_l, y_l, X_u, 1.0, C_u, balance=0.2)]
        right.append((np.sign(X_u @ w + b) == truth).mean())
    assert right[0] < 0.95 and right[1] == 1.0


def test_no_unlabeled_points_and_nothing_is_changed():
    X_l, y_l = np.array([[-1.0], [1.0]]), np.array([-1, 1])
    lines = [(np.array([1.0]), 0.0)]
    assert (
        best_line(lines, X_l, y_l, NONE, 1.0, 1.0) == 0
        and best_line(lines, X_l, y_l, NONE, 1.0, 1.0, 0.5) == 0
    )
    assert X_l.tolist() == [[-1], [1]] and y_l.tolist() == [-1, 1]
