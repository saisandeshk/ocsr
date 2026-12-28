import numpy as np

from _load import load_solution

_module = load_solution(__file__)
linear_kernel = _module.linear_kernel
train = _module.train


def with_weights(X, y, X_new, rate, steps):
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        w = w - rate * sum((X[i] @ w - y[i]) * X[i] for i in range(len(X)))
    return X_new @ w


def test_the_kernel_by_hand():
    got = linear_kernel(
        np.array([[1.0, 2.0], [0.0, 1.0], [3.0, 0.0]]),
        np.array([[1.0, 1.0], [2.0, -1.0]]),
    )
    assert np.allclose(got, [[3, 0], [1, -1], [3, 6]])


def test_one_step_with_one_example():
    # w becomes 0.1 * 5 * (1, 2), so the answer to (3, 1) is 0.5 * 5.
    got = train(np.array([[5.0]]), np.array([5.0]), np.array([[5.0]]), 0.1, 1)
    assert got.shape == (1,) and np.allclose(got, [2.5])


def test_no_step_leaves_all_answers_at_zero():
    assert np.array_equal(
        train(np.eye(2), np.ones(2), np.ones((3, 2)), 0.1, 0), np.zeros(3)
    )


def test_agrees_with_training_the_weights():
    rng = np.random.default_rng(0)
    for N, D, M in ((5, 3, 4), (4, 9, 2), (3, 3, 3)):
        X, y, X_new = (
            rng.normal(size=(N, D)),
            rng.normal(size=N),
            rng.normal(size=(M, D)),
        )
        for steps in (1, 2, 30):
            got = train(linear_kernel(X, X), y, linear_kernel(X_new, X), 0.05, steps)
            assert got.shape == (M,) and np.allclose(
                got, with_weights(X, y, X_new, 0.05, steps)
            ), (N, D, steps)


def test_many_steps_reach_the_targets_if_there_are_enough_weights():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(5, 50)), rng.normal(size=5)
    K = linear_kernel(X, X)
    assert np.allclose(train(K, y, K, 0.02, 500), y, atol=1e-3)


def test_examples_that_share_nothing_do_not_touch_each_other():
    K = np.diag([1.0, 2.0])
    got = train(K, np.array([4.0, 0.0]), K, 0.5, 3)
    assert np.allclose(got, [4 * (1 - 0.5**3), 0])


def test_another_kernel_solves_what_a_linear_model_cannot():
    X = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 1.0], [-1.0, -1.0]])
    y, K = np.array([1.0, -1.0, -1.0, 1.0]), linear_kernel(X, X)
    assert np.allclose(train(K, y, K, 0.05, 300), 0)
    assert np.allclose(train((1 + K) ** 2, y, (1 + K) ** 2, 0.05, 300), y, atol=1e-6)


def test_nothing_is_changed():
    K, y, K_new = np.array([[2.0]]), np.array([3.0]), np.array([[1.0]])
    train(K, y, K_new, 0.1, 4)
    assert K.tolist() == [[2]] and y.tolist() == [3] and K_new.tolist() == [[1]]
