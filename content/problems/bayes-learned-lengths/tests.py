import time
import tracemalloc

import numpy as np
from scipy.stats import multivariate_normal

from _load import load_solution

mod = load_solution(__file__)
log_evidence, slopes, learn = mod.log_evidence, mod.slopes, mod.learn


def covariance(X, logs):
    """The matrix K, one pair of points at a time."""
    K = np.empty((len(X), len(X)))
    for i, j in np.ndindex(K.shape):
        far = sum(((X[i] - X[j]) / np.exp(logs[:-2])) ** 2)
        K[i, j] = np.exp(logs[-2]) * np.exp(-far / 2) + (i == j) * np.exp(logs[-1])
    return K


def right(X, y, logs):
    return multivariate_normal(np.zeros(len(X)), covariance(X, logs)).logpdf(y)


def curve(X):
    return np.sin(2 * X[:, 0]) + 0.5 * X[:, 2] ** 2 - 0.67


def data(seed, n=80, noise=0.1):
    rng = np.random.default_rng(seed)
    X = rng.uniform(-2, 2, (n, 4))
    return X, curve(X) + rng.normal(0, noise, n)


def test_the_evidence_of_a_single_point_by_hand():
    X, y = np.array([[7.0, 1.0]]), np.array([3.0])
    got = log_evidence(X, y, np.log([5.0, 6.0, 1.5, 0.5]))
    np.testing.assert_allclose(got, -9 / 4 - np.log(2) / 2 - np.log(2 * np.pi) / 2)
    assert type(got) is float


def test_the_evidence_is_the_density_of_a_normal_distribution():
    rng = np.random.default_rng(0)
    for n, d in ((2, 1), (9, 3), (30, 2)):
        X, y, logs = rng.normal(size=(n, d)), rng.normal(size=n), rng.normal(size=d + 2)
        np.testing.assert_allclose(log_evidence(X, y, logs), right(X, y, logs))


def test_the_determinant_does_not_vanish_with_many_points():
    X, y = data(1, n=600)
    logs = np.log([0.8, 5.0, 2.0, 5.0, 1.0, 1e-2])
    K = mod.kernel(X, X, logs) + 1e-2 * np.eye(600)
    values = np.linalg.eigvalsh(K)
    assert np.prod(values) == 0
    fit = y @ np.linalg.solve(K, y) + np.log(values).sum() + 600 * np.log(2 * np.pi)
    np.testing.assert_allclose(log_evidence(X, y, logs), -fit / 2)


def test_the_slopes_of_a_single_point_by_hand():
    X, y = np.array([[7.0, 1.0]]), np.array([3.0])
    got = slopes(X, y, np.log([5.0, 6.0, 1.5, 0.5]))
    share = (9 / 4 - 1 / 2) / 2
    np.testing.assert_allclose(got, [0, 0, 1.5 * share, 0.5 * share], atol=1e-12)


def test_the_slopes_agree_with_small_changes():
    rng = np.random.default_rng(2)
    for n, d in ((3, 1), (12, 3), (8, 5)):
        X, y = rng.normal(size=(n, d)), rng.normal(size=n)
        logs = rng.uniform(-1, 1, d + 2)
        before = X.copy(), y.copy(), logs.copy()
        got = slopes(X, y, logs)
        assert got.shape == (d + 2,)
        assert all((a == b).all() for a, b in zip((X, y, logs), before))
        for i, move in enumerate(1e-5 * np.eye(d + 2)):
            slope = (right(X, y, logs + move) - right(X, y, logs - move)) / 2e-5
            np.testing.assert_allclose(got[i], slope, atol=1e-6, rtol=1e-6)


def test_many_inputs_do_not_need_a_table_for_each():
    rng = np.random.default_rng(3)
    X, y = rng.normal(size=(300, 80)), rng.normal(size=300)
    logs = np.full(82, 2.0)
    start = time.thread_time()
    tracemalloc.start()
    try:
        slopes(X, y, logs)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 20_000_000 < 300 * 300 * 80 * 8
    assert time.thread_time() - start < 3


def test_learning_ends_on_a_top():
    for seed in (4, 5, 6):
        X, y = data(seed)
        start = np.zeros(6)
        logs = learn(X, y, start)
        assert logs.shape == (6,) and (start == 0).all()
        assert abs(slopes(X, y, logs)).max() < 0.011
        true_ones = np.log([1.5, 1e3, 3.5, 1e3, 10.0, 0.01])
        assert right(X, y, logs) > right(X, y, true_ones) - 1


def test_inputs_that_do_not_matter_get_a_great_length():
    X, y = data(7)
    logs = learn(X, y, np.zeros(6))
    lengths, noise = np.exp(logs[:4]), np.exp(logs[-1] / 2)
    assert lengths[[0, 2]].max() < 8 and lengths[[1, 3]].min() > 15
    assert 0.07 < noise < 0.13


def test_what_was_learned_predicts_new_points():
    X, y = data(8)
    X_new = np.random.default_rng(9).uniform(-2, 2, (300, 4))
    error = []
    for logs in (np.zeros(6), learn(X, y, np.zeros(6))):
        K = mod.kernel(X, X, logs) + np.exp(logs[-1]) * np.eye(len(X))
        guess = mod.kernel(X_new, X, logs) @ np.linalg.solve(K, y)
        error.append(np.sqrt(np.mean((guess - curve(X_new)) ** 2)))
    assert error[1] < 0.1 and error[0] > 3 * error[1]
