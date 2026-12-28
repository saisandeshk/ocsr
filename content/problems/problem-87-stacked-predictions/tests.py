import numpy as np

from _load import load_solution

_module = load_solution(__file__)
out_of_fold, stacking_weights = _module.out_of_fold, _module.stacking_weights


def _mean(X, y):
    return lambda Q: np.full(len(Q), y.mean())


def _memory(X, y):
    return lambda Q: y[np.abs(Q[:, :1] - X[:, 0]).argmin(axis=1)]


def _line(X, y):
    A = np.column_stack([X, np.ones(len(X))])
    w = np.linalg.lstsq(A, y, rcond=None)[0]
    return lambda Q: np.column_stack([Q, np.ones(len(Q))]) @ w


def _folds(N, k, seed=0):
    parts = np.array_split(np.random.default_rng(seed).permutation(N), k)
    return [(np.concatenate(parts[:i] + parts[i + 1 :]), parts[i]) for i in range(k)]


def test_the_mean_of_the_other_rows():
    X, y = np.zeros((4, 1)), np.array([1.0, 2, 3, 10])
    folds = [(np.array([2, 3]), np.array([0, 1])), (np.array([0, 1]), np.array([2, 3]))]
    assert np.allclose(out_of_fold(X, y, folds, _mean), [6.5, 6.5, 1.5, 1.5])


def test_the_predictions_stand_at_their_rows():
    # A line is learned exactly from any rows, so each prediction has to be the value
    # of its own row.
    X = np.random.default_rng(1).normal(size=(17, 2))
    y = 3 * X[:, 0] - X[:, 1] + 2
    got = out_of_fold(X, y, _folds(17, 4), _line)
    assert got.shape == (17,) and np.allclose(got, y)


def test_nobody_is_asked_about_a_known_row():
    X, y = np.arange(12.0)[:, None], np.arange(12.0) * 10
    seen = []

    def fit(a, b):
        assert np.array_equal(b, a[:, 0] * 10)
        seen.append(len(a))

        def predict(q):
            assert not set(q[:, 0]) & set(a[:, 0])
            return np.zeros(len(q))

        return predict

    out_of_fold(X, y, _folds(12, 3), fit)
    assert seen == [8, 8, 8]


def test_the_weights_are_least_squares():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(60, 1))
    y = X[:, 0] + rng.normal(size=60)
    folds = _folds(60, 5)
    P = np.array([out_of_fold(X, y, folds, fit) for fit in (_memory, _line)]).T
    got = stacking_weights(X, y, folds, [_memory, _line])
    # At the best weights, no column says anything about the error that is left.
    assert got.shape == (2,) and np.allclose(P.T @ (P @ got - y), 0)


def test_memory_gets_no_reward():
    rng = np.random.default_rng(3)
    X, y = rng.uniform(size=(300, 1)), 5 + rng.normal(size=300)
    w = stacking_weights(X, y, _folds(300, 5), [_memory, _mean])
    assert abs(w[0]) < 0.2 and w[1] > 0.8


def test_the_models_keep_their_order():
    rng = np.random.default_rng(4)
    X = rng.uniform(-1, 1, size=(100, 1))
    y = 4 * X[:, 0] + 1
    folds = _folds(100, 4)
    assert np.allclose(stacking_weights(X, y, folds, [_line, _mean]), [1, 0], atol=1e-6)
    assert np.allclose(stacking_weights(X, y, folds, [_mean, _line]), [0, 1], atol=1e-6)


def test_a_single_model_and_unchanged_data():
    rng = np.random.default_rng(5)
    X, y = rng.normal(size=(20, 1)), rng.normal(size=20) + 3
    copies = X.copy(), y.copy()
    assert stacking_weights(X, y, _folds(20, 4), [_mean]).shape == (1,)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
