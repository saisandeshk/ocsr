import numpy as np

from _load import load_solution

_module = load_solution(__file__)
fold_batchnorm, fold_network = _module.fold_batchnorm, _module.fold_network


def _norm(rng, n):
    return (
        "batchnorm",
        rng.normal(size=n),
        rng.normal(size=n),
        rng.normal(size=n),
        rng.uniform(0.01, 4, size=n),
    )


def _run(layers, x):
    """The network without any folding, for a batch (N, features)."""
    for kind, *weights in layers:
        if kind == "linear":
            x = x @ weights[0].T + weights[1]
        elif kind == "batchnorm":
            gamma, beta, mean, var = weights
            x = gamma * (x - mean) / np.sqrt(var + 1e-5) + beta
        else:
            x = np.maximum(x, 0)
    return x


def test_folding_by_hand():
    # With eps = 0 the factors are 2/2 = 1 and 6/3 = 2,
    # and b' = [1 * (1 - 3) + 10, 2 * (4 - 1) + 20].
    W, b = fold_batchnorm(
        np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]),
        np.array([1.0, 4.0]),
        gamma=np.array([2.0, 6.0]),
        beta=np.array([10.0, 20.0]),
        mean=np.array([3.0, 1.0]),
        var=np.array([4.0, 9.0]),
        eps=0.0,
    )
    assert np.allclose(W, [[1, 2, 3], [8, 10, 12]]) and np.allclose(b, [8, 26])


def test_one_layer_does_the_work_of_two():
    rng = np.random.default_rng(0)
    W, b, norm = rng.normal(size=(4, 4)), rng.normal(size=4), _norm(rng, 4)
    x = rng.normal(size=(6, 4))
    folded = fold_batchnorm(W, b, *norm[1:])
    assert np.allclose(
        _run([("linear", *folded)], x), _run([("linear", W, b), norm], x)
    )


def test_eps_counts_for_channels_that_hardly_move():
    ones = np.ones(2)
    W, _ = fold_batchnorm(
        np.ones((2, 1)), 0 * ones, ones, 0 * ones, 0 * ones, np.array([0.0, 1.0])
    )
    assert np.allclose(W, [[1 / np.sqrt(1e-5)], [1 / np.sqrt(1 + 1e-5)]])


def test_a_convolution_is_folded_by_its_channels():
    rng = np.random.default_rng(1)
    W, b, norm = rng.normal(size=(3, 2, 5, 4)), rng.normal(size=3), _norm(rng, 3)
    folded_W, folded_b = fold_batchnorm(W, b, *norm[1:])
    assert folded_W.shape == W.shape and folded_b.shape == (3,)
    # One place of the image: the kernel lies on a patch.
    patch = rng.normal(size=(2, 5, 4))
    before = np.array([np.sum(W[c] * patch) for c in range(3)]) + b
    after = np.array([np.sum(folded_W[c] * patch) for c in range(3)]) + folded_b
    assert np.allclose(after, _run([norm], before[None])[0])


def test_a_network_gives_the_same_outputs():
    rng = np.random.default_rng(2)
    layers = [
        ("linear", rng.normal(size=(5, 3)), rng.normal(size=5)),
        _norm(rng, 5),
        ("relu",),
        ("linear", rng.normal(size=(2, 5)), rng.normal(size=2)),
        _norm(rng, 2),
    ]
    folded, x = fold_network(layers), rng.normal(size=(7, 3))
    assert [layer[0] for layer in folded] == ["linear", "relu", "linear"]
    assert np.allclose(_run(folded, x), _run(layers, x))


def test_a_norm_that_follows_something_else_stays():
    rng = np.random.default_rng(3)
    layers = [
        _norm(rng, 3),
        ("relu",),
        _norm(rng, 3),
        ("linear", rng.normal(size=(3, 3)), rng.normal(size=3)),
    ]
    folded, x = fold_network(layers), rng.normal(size=(4, 3))
    assert [layer[0] for layer in folded] == [
        "batchnorm",
        "relu",
        "batchnorm",
        "linear",
    ]
    assert np.allclose(_run(folded, x), _run(layers, x))


def test_a_norm_behind_a_relu_stays_in_a_network_that_begins_with_weights():
    rng = np.random.default_rng(7)
    layers = [
        ("linear", rng.normal(size=(3, 2)), rng.normal(size=3)),
        ("relu",),
        _norm(rng, 3),
    ]
    folded, x = fold_network(layers), rng.normal(size=(4, 2))
    assert [layer[0] for layer in folded] == ["linear", "relu", "batchnorm"]
    assert np.allclose(_run(folded, x), _run(layers, x))


def test_two_norms_in_a_row_are_both_folded():
    rng = np.random.default_rng(4)
    layers = [
        ("linear", rng.normal(size=(3, 2)), rng.normal(size=3)),
        _norm(rng, 3),
        _norm(rng, 3),
    ]
    folded, x = fold_network(layers), rng.normal(size=(4, 2))
    assert len(folded) == 1 and np.allclose(_run(folded, x), _run(layers, x))


def test_a_convolution_keeps_its_kind():
    rng = np.random.default_rng(5)
    folded = fold_network(
        [("conv", rng.normal(size=(3, 1, 2, 2)), np.zeros(3)), _norm(rng, 3), ("relu",)]
    )
    assert [layer[0] for layer in folded] == ["conv", "relu"] and folded[0][
        1
    ].shape == (3, 1, 2, 2)


def test_an_empty_network():
    assert fold_network([]) == []


def test_the_original_network_can_still_be_used():
    rng = np.random.default_rng(6)
    layers = [("linear", rng.normal(size=(3, 2)), rng.normal(size=3)), _norm(rng, 3)]
    x = rng.normal(size=(4, 2))
    want = _run(layers, x)
    fold_network(layers)
    assert len(layers) == 2 and np.array_equal(_run(layers, x), want)
