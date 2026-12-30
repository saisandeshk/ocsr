import numpy as np

from _load import load_solution

_module = load_solution(__file__)
svm_subgradient, train_svm = _module.svm_subgradient, _module.train_svm
objective = load_solution("problem-55-linear-svm-hinge-loss").svm_objective


def _random(seed=0, N=20, d=3):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, d)), rng.choice([-1, 1], size=N), rng.normal(size=d), 0.4


def test_the_slopes_by_hand():
    # Margins 2, 0.5 and -1: the last two pull with 1 * [0.5] and -1 * [1].
    X, y = np.array([[2.0], [0.5], [1.0]]), np.array([1, 1, -1])
    g_w, g_b = svm_subgradient(X, y, np.array([1.0]), 0.0, 0.3)
    assert (
        np.allclose(g_w, [0.3 - (0.5 - 1.0) / 3])
        and np.isclose(g_b, 0)
        and isinstance(g_b, float)
    )


def test_the_constant_gets_the_mean_too():
    # Margins 2, 0.5 and 0.25: the last two pull b up, each with a third.
    X, y = np.array([[2.0], [0.5], [0.25]]), np.array([1, 1, 1])
    assert np.isclose(svm_subgradient(X, y, np.array([1.0]), 0.0, 0.3)[1], -2 / 3)


def test_the_slopes_by_finite_differences():
    X, y, w, b = _random()
    g_w, g_b = svm_subgradient(X, y, w, b, 0.7)
    assert g_w.shape == (3,)
    h = 1e-6
    for j in range(3):
        e = h * np.eye(3)[j]
        want = (objective(X, y, w + e, b, 0.7) - objective(X, y, w - e, b, 0.7)) / (
            2 * h
        )
        assert np.isclose(g_w[j], want, atol=1e-6)
    want = (objective(X, y, w, b + h, 0.7) - objective(X, y, w, b - h, 0.7)) / (2 * h)
    assert np.isclose(g_b, want, atol=1e-6)


def test_an_example_in_the_corner_does_not_pull():
    X, y = np.array([[1.0], [-1.0]]), np.array([1, -1])
    g_w, g_b = svm_subgradient(X, y, np.array([1.0]), 0.0, 0.0)
    assert np.array_equal(g_w, [0]) and g_b == 0


def test_the_street_reaches_from_edge_to_edge():
    # -1 and 3 are the closest members: the middle is 1 and half the street 2,
    # so w = 1/2 and b = -1/2.
    X, y = np.array([[-5.0], [-1.0], [3.0], [4.0]]), np.array([-1, -1, 1, 1])
    w, b = train_svm(X, y, reg=0.05, lr=0.01, steps=3000)
    assert (
        np.allclose(w, [0.5], atol=0.01)
        and np.isclose(b, -0.5, atol=0.01)
        and isinstance(b, float)
    )


def test_the_best_point_is_returned_and_not_the_last():
    X, y, _, _ = _random(1)
    for steps in (1, 7, 30, 31, 32):
        w, b, visited = np.zeros(3), 0.0, []
        for _ in range(steps + 1):
            visited.append((objective(X, y, w, b, 0.1), w, b))
            g_w, g_b = svm_subgradient(X, y, w, b, 0.1)
            w, b = w - 0.8 * g_w, b - 0.8 * g_b
        lowest = min(visited, key=lambda v: v[0])
        got_w, got_b = train_svm(X, y, 0.1, 0.8, steps)
        assert np.allclose(got_w, lowest[1]) and np.isclose(got_b, lowest[2])


def test_the_start_can_be_the_best():
    # A huge step goes far beyond everything.
    X, y = np.array([[1.0], [2.0], [3.0]]), np.array([1, -1, 1])
    w, b = train_svm(X, y, 1.0, 1000.0, 1)
    assert np.array_equal(w, [0]) and b == 0


def test_no_steps_at_all():
    X, y, _, _ = _random(2)
    w, b = train_svm(X, y, 0.1, 0.1, 0)
    assert np.array_equal(w, [0, 0, 0]) and b == 0


def test_nothing_that_is_passed_in_changes():
    X, y, w, b = _random(3)
    copies = X.copy(), y.copy(), w.copy()
    svm_subgradient(X, y, w, b, 0.1)
    train_svm(X, y, 0.1, 0.1, 5)
    assert all(np.array_equal(a, c) for a, c in zip((X, y, w), copies))
