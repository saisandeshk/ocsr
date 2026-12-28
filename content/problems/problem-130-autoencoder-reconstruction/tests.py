import numpy as np

from _load import load_solution

_module = load_solution(__file__)
autoencoder_grads, train_autoencoder, row_errors = (
    _module.autoencoder_grads,
    _module.train_autoencoder,
    _module.row_errors,
)


def machine(N=300, D=6, k=2, noise=0.05, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(N, k)) @ rng.normal(size=(k, D)) + noise * rng.normal(
        size=(N, D)
    )
    return X - X.mean(axis=0)


def test_the_loss_of_one_row_by_hand():
    # The code is 1 * 1 + 2 * 1 = 3, the copy (3, 0), the errors 2 and -2.
    loss, _, _ = autoencoder_grads(
        np.array([[1.0, 2.0]]), np.array([[1.0], [1.0]]), np.array([[1.0, 0.0]])
    )
    assert loss == 4 and type(loss) is float


def test_the_gradients_agree_with_small_differences():
    rng = np.random.default_rng(1)
    X, parts = (
        rng.normal(size=(7, 4)),
        [rng.normal(size=(4, 3)), rng.normal(size=(3, 4))],
    )
    _, *grads = autoencoder_grads(X, *parts)
    for which in (0, 1):
        assert grads[which].shape == parts[which].shape
        for index in np.ndindex(parts[which].shape):
            up, down = ([p.copy() for p in parts] for _ in range(2))
            up[which][index] += 1e-6
            down[which][index] -= 1e-6
            slope = (
                autoencoder_grads(X, *up)[0] - autoencoder_grads(X, *down)[0]
            ) / 2e-6
            assert np.isclose(grads[which][index], slope, atol=1e-6)


def test_the_start_is_drawn_as_the_page_says():
    X = machine()
    W_e, W_d = train_autoencoder(X, 2, 0, 0.1, np.random.default_rng(3))
    rng = np.random.default_rng(3)
    assert np.allclose(W_e, 0.1 * rng.normal(size=(6, 2))) and np.allclose(
        W_d, 0.1 * rng.normal(size=(2, 6))
    )


def test_both_matrices_step_from_the_same_place():
    X = machine()
    W_e, W_d = train_autoencoder(X, 2, 0, 0.1, np.random.default_rng(4))
    for _ in range(3):
        _, a, b = autoencoder_grads(X, W_e, W_d)
        W_e, W_d = W_e - 0.2 * a, W_d - 0.2 * b
    got = train_autoencoder(X, 2, 3, 0.2, np.random.default_rng(4))
    assert np.allclose(got[0], W_e) and np.allclose(got[1], W_d)


def test_it_gets_as_close_as_the_best_plane():
    X = machine(noise=0.2)
    values = np.linalg.svd(X, compute_uv=False)
    for k in (1, 2):
        loss, _, _ = autoencoder_grads(
            X, *train_autoencoder(X, k, 3000, 0.2, np.random.default_rng(5))
        )
        best = (values[k:] ** 2).sum() / X.size
        assert best - 1e-12 <= loss < 1.02 * best


def test_the_error_of_a_row_is_a_sum_over_its_columns():
    X = np.array([[1.0, 2.0], [0.0, 0.0], [3.0, 1.0]])
    W_e, W_d = np.array([[1.0], [0.0]]), np.array([[1.0, 1.0]])
    assert np.allclose(row_errors(X, W_e, W_d), [1, 0, 4])


def test_a_broken_sensor_stands_out():
    X = machine(N=400, D=8, seed=6)
    W_e, W_d = train_autoencoder(X, 2, 1500, 0.2, np.random.default_rng(7))
    healthy = row_errors(X, W_e, W_d)
    broken = X[:50].copy()
    broken[:, 3] = X[
        50:100, 3
    ]  # a value that is common by itself, and belongs to another moment
    assert np.median(row_errors(broken, W_e, W_d)) > 5 * np.quantile(healthy, 0.99)


def test_what_is_passed_in_stays():
    X, W_e, W_d = np.ones((3, 2)), np.ones((2, 1)), np.ones((1, 2))
    autoencoder_grads(X, W_e, W_d)
    train_autoencoder(X, 1, 2, 0.1, np.random.default_rng(0))
    row_errors(X, W_e, W_d)
    assert (X == 1).all() and (W_e == 1).all() and (W_d == 1).all()
