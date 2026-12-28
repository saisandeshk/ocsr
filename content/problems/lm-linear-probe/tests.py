import numpy as np

from _load import load_solution

_module = load_solution(__file__)
train_linear_probe, probe_accuracy = _module.train_linear_probe, _module.probe_accuracy
probe_layers = _module.probe_layers


def _data(N=200, d=5, seed=0):
    """Marks that depend on column 2 alone."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(N, d))
    return X, (X[:, 2] > 0.2).astype(int)


def test_the_first_step_by_hand():
    # All predictions are 1/2, so the errors are -1/2,
    # 1/2, -1/2 and b gets a third of 1/2.
    X, y = np.array([[2.0, 0.0], [0.0, 1.0], [4.0, 1.0]]), np.array([1, 0, 1])
    w, b = train_linear_probe(X, y, steps=1, lr=3.0, l2=0.7)
    assert np.allclose(w, [3, 0]) and np.isclose(b, 0.5)
    assert isinstance(b, float)


def test_the_second_step_by_hand():
    # After one step w = 1/2 and b = 0.
    # The scores are 1/2 and -1/2, so p - y = -+sigmoid(-1/2).
    X, y = np.array([[1.0], [-1.0]]), np.array([1, 0])
    w, b = train_linear_probe(X, y, steps=2, lr=1.0, l2=0.1)
    assert np.allclose(w, 0.5 + 1 / (1 + np.exp(0.5)) - 0.1 * 0.5) and np.isclose(b, 0)


def test_both_gradients_use_the_old_values():
    X, y = np.array([[1.0, 2.0], [3.0, 1.0], [2.0, 5.0]]), np.array([1, 0, 1])
    w, b = np.zeros(2), 0.0
    for _ in range(3):
        p = 1 / (1 + np.exp(-(X @ w + b)))
        grad_w, grad_b = X.T @ (p - y) / 3 + 0.2 * w, np.mean(p - y)
        w, b = w - 0.5 * grad_w, b - 0.5 * grad_b
    got_w, got_b = train_linear_probe(X, y, steps=3, lr=0.5, l2=0.2)
    assert np.allclose(got_w, w) and np.isclose(got_b, b)


def test_the_probe_finds_the_column_that_matters():
    X, y = _data()
    w, b = train_linear_probe(X, y, steps=500, lr=1.0, l2=0.0)
    assert np.argmax(np.abs(w)) == 2 and w[2] > 0 and b < 0
    assert probe_accuracy(X, y, w, b) > 0.95


def test_the_penalty_keeps_the_direction_short():
    X, y = _data()
    free, _ = train_linear_probe(X, y, steps=300, lr=0.5, l2=0.0)
    held, _ = train_linear_probe(X, y, steps=300, lr=0.5, l2=0.5)
    assert np.linalg.norm(held) < np.linalg.norm(free) / 2


def test_the_accuracy_by_hand():
    X, y = np.array([[1.0], [-1.0], [3.0], [0.5]]), np.array([1, 0, 0, 1])
    got = probe_accuracy(X, y, np.array([1.0]), 0.0)
    assert got == 0.75 and isinstance(got, float)
    assert probe_accuracy(X, y, np.array([1.0]), -0.7) == 0.5


def test_a_score_of_zero_means_zero():
    X = np.ones((4, 2))
    assert probe_accuracy(X, np.array([0, 0, 0, 1]), np.zeros(2), 0.0) == 0.75


def test_random_marks_are_learned_by_heart_and_worth_nothing():
    # 40 examples with 60 numbers each: the training score is perfect,
    # the honest one is near a coin.
    rng = np.random.default_rng(3)
    X, y = rng.normal(size=(440, 60)), rng.integers(0, 2, size=440)
    w, b = train_linear_probe(X[:40], y[:40], steps=300, lr=0.5, l2=0.0)
    assert probe_accuracy(X[:40], y[:40], w, b) == 1.0
    assert abs(probe_layers(X[None], y, 40, steps=300, lr=0.5, l2=0.0)[0] - 0.5) < 0.1


def test_the_layer_that_knows_it():
    X, y = _data(N=300, seed=4)
    noise = np.random.default_rng(5).normal(size=X.shape)
    got = probe_layers(
        np.stack([noise, X + noise, X]), y, 200, steps=300, lr=1.0, l2=0.0
    )
    assert got.shape == (3,)
    assert got[0] < 0.65 < got[1] < 0.9 < got[2]


def test_each_layer_is_trained_on_the_first_and_measured_on_the_rest():
    X, y = _data(N=30, seed=6)
    acts = np.stack([X, X[:, ::-1] ** 2])
    got = probe_layers(acts, y, 18, steps=20, lr=0.5, l2=0.1)
    for layer, value in zip(acts, got):
        w, b = train_linear_probe(layer[:18], y[:18], 20, 0.5, 0.1)
        assert np.isclose(value, np.mean((layer[18:] @ w + b > 0) == y[18:]))


def test_large_activations_and_unchanged_arguments():
    X, y = _data(N=20)
    X = X * 1000
    keep_X, keep_y = X.copy(), y.copy()
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        w, b = train_linear_probe(X, y, steps=20, lr=1.0, l2=0.0)
    assert np.isfinite(w).all() and np.isfinite(b)
    assert np.array_equal(X, keep_X) and np.array_equal(y, keep_y)
