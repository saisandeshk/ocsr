import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
propagate, settled = mod.propagate, mod.settled
PATH = np.array([[0.0, 1.0, 0.0], [1.0, 0.0, 1.0], [0.0, 1.0, 0.0]])


def random_ties(seed, N=12):
    W = np.random.default_rng(seed).random((N, N))
    W = W + W.T
    np.fill_diagonal(W, 0)
    return W


def test_one_step_along_a_path():
    # The middle has two ties, the ends one: S is 1 / sqrt(2) for each tie.
    Y = np.array([[1.0, 0.0], [0.0, 0.0], [0.0, 1.0]])
    got = propagate(PATH, Y, 0.5, 1)
    assert np.allclose(got, [[0.5, 0], [0.5 / np.sqrt(2)] * 2, [0, 0.5]])


def test_the_second_step_uses_the_first():
    Y = np.array([[1.0], [0.0], [0.0]])
    # After one step: 0.5, 0.354, 0.
    # The ends hear 0.354 / sqrt(2) = 0.25 now, the middle 0.5 / sqrt(2).
    assert np.allclose(
        propagate(PATH, Y, 0.5, 2)[:, 0], [0.5 + 0.125, 0.25 / np.sqrt(2), 0.125]
    )


def test_uneven_ties_agree_with_loops():
    W, rng = random_ties(0), np.random.default_rng(1)
    Y = rng.random((12, 3))
    d = W.sum(axis=1)
    F = Y.copy()
    for _ in range(4):
        F = np.array(
            [
                [
                    0.7
                    * sum(W[i, j] / np.sqrt(d[i] * d[j]) * F[j, k] for j in range(12))
                    + 0.3 * Y[i, k]
                    for k in range(3)
                ]
                for i in range(12)
            ]
        )
    got = propagate(W, Y, 0.7, 4)
    assert got.shape == (12, 3) and np.allclose(got, F)


def test_many_steps_lead_to_the_settled_scores():
    W = random_ties(2)
    Y = np.eye(12)[:, :4]
    for alpha in (0.2, 0.9):
        assert np.allclose(propagate(W, Y, alpha, 400), settled(W, Y, alpha))


def test_the_settled_scores_do_not_change_any_more():
    W, Y = random_ties(3), np.eye(12)[:, :2]
    F = settled(W, Y, 0.95)
    r = np.sqrt(W.sum(axis=1))
    assert np.allclose(F, 0.95 * (W / np.outer(r, r)) @ F + 0.05 * Y)


def test_a_label_stays_on_its_own_island():
    W = np.zeros((6, 6))
    W[:3, :3] = W[3:, 3:] = 1 - np.eye(3)
    Y = np.zeros((6, 2))
    Y[0, 0] = Y[5, 1] = 1
    F = settled(W, Y, 0.9)
    assert (
        F.argmax(axis=1).tolist() == [0, 0, 0, 1, 1, 1]
        and np.allclose(F[:3, 1], 0)
        and np.allclose(F[3:, 0], 0)
    )


def test_two_crescents_and_two_labels():
    t = np.linspace(0, np.pi, 50)
    A = np.column_stack([np.cos(t), np.sin(t)])
    X, truth = np.vstack([A, [1, 0.5] - A]), np.repeat([0, 1], 50)
    squared = ((X[:, None] - X) ** 2).sum(axis=2)
    Y = np.zeros((100, 2))
    Y[25, 0] = Y[75, 1] = 1
    W = np.exp(-squared / 0.02) * (1 - np.eye(100))
    assert (settled(W, Y, 0.99).argmax(axis=1) == truth).all()
    assert (squared[:, [25, 75]].argmin(axis=1) == truth).mean() < 0.85


def test_it_agrees_with_scikit_learn():
    module = pytest.importorskip("sklearn.semi_supervised")
    rng = np.random.default_rng(4)
    X = np.vstack([rng.normal(size=(20, 2)), rng.normal(size=(20, 2)) + 3])
    y = np.full(40, -1)
    y[[0, 1, 20, 21]] = [0, 0, 1, 1]
    model = module.LabelSpreading(gamma=2.0, alpha=0.6, max_iter=500, tol=1e-12).fit(
        X, y
    )
    W = np.exp(-2.0 * ((X[:, None] - X) ** 2).sum(axis=2)) * (1 - np.eye(40))
    F = settled(W, np.eye(2)[y] * (y >= 0)[:, None], 0.6)
    assert np.allclose(
        F / F.sum(axis=1, keepdims=True), model.label_distributions_, atol=1e-6
    )


def test_no_steps_and_nothing_is_changed():
    Y = np.array([[1, 0], [0, 0], [0, 1]])
    W = PATH.copy()
    F = propagate(W, Y, 0.5, 0)
    F += 0.5
    propagate(W, Y, 0.5, 3)
    settled(W, Y, 0.5)
    assert Y.tolist() == [[1, 0], [0, 0], [0, 1]] and np.array_equal(W, PATH)
