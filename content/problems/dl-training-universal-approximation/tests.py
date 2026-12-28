import numpy as np

from _load import load_solution

_module = load_solution(__file__)
hidden, fit, predict = _module.hidden, _module.fit, _module.predict


def test_the_hidden_values_of_two_points():
    got = hidden(
        np.array([[1.0, 2.0], [-1.0, 0.0]]),
        np.array([[1.0, 1.0], [0.0, -1.0], [-2.0, 0.0]]),
        np.array([0.0, 1.0, 0.5]),
    )
    assert np.allclose(got, [[3, 0, 0, 1], [0, 1, 2.5, 1]])


def test_the_random_layer_is_drawn_as_the_page_says():
    X, y = np.random.default_rng(0).normal(size=(30, 3)), np.arange(30.0)
    W, b, c = fit(X, y, 7, np.random.default_rng(5))
    rng = np.random.default_rng(5)
    want = rng.normal(size=(7, 3))
    assert np.allclose(W, want / np.sqrt((want**2).sum(axis=1))[:, None])
    assert np.allclose(b, rng.uniform(-1, 1, size=7) * np.sqrt(3)) and c.shape == (8,)


def test_the_last_layer_leaves_nothing_that_it_could_explain():
    rng = np.random.default_rng(1)
    X, y = rng.uniform(-1, 1, size=(200, 2)), rng.normal(size=200)
    network = fit(X, y, 10, rng)
    rest = y - predict(X, network)
    assert np.allclose(hidden(X, *network[:2]).T @ rest, 0, atol=1e-8)


def test_a_constant_needs_only_the_last_column():
    X = np.random.default_rng(2).uniform(-1, 1, size=(50, 4))
    network = fit(X, np.full(50, 3.0), 5, np.random.default_rng(0))
    assert np.allclose(predict(10 * X, network), 3)


def test_a_network_of_the_same_kind_is_found_again():
    # The values come from a network with the same random layer,
    # so its last layer is the answer.
    X = np.random.default_rng(3).uniform(-1, 1, size=(300, 2))
    W, b, _ = fit(X, np.zeros(300), 6, np.random.default_rng(8))
    c = np.array([1.0, -2.0, 0.5, 3.0, 0.0, -1.0, 4.0])
    y = predict(X, (W, b, c))
    assert np.allclose(
        predict(-X, fit(X, y, 6, np.random.default_rng(8))), predict(-X, (W, b, c))
    )


def test_more_units_come_closer_with_one_input():
    X = np.linspace(-1, 1, 400)[:, None]
    y = np.abs(X[:, 0]) + np.sin(5 * X[:, 0])
    errors = [
        np.mean((predict(X, fit(X, y, H, np.random.default_rng(4))) - y) ** 2)
        for H in (3, 30, 300)
    ]
    assert errors[0] > 20 * errors[1] > 400 * errors[2]


def test_the_same_units_miss_most_with_eight_inputs():
    missed = []
    for D in (1, 8):
        X = np.random.default_rng(6).uniform(-1, 1, size=(2000, D))
        y = np.sin(4 * np.linalg.norm(X, axis=1))
        off = (
            predict(X[1000:], fit(X[:1000], y[:1000], 60, np.random.default_rng(7)))
            - y[1000:]
        )
        missed.append(np.mean(off**2) / y[1000:].var())
    assert missed[0] < 0.01 and missed[1] > 0.4


def test_what_is_passed_in_stays():
    X, y = np.ones((4, 2)), np.arange(4.0)
    fit(X, y, 3, np.random.default_rng(0))
    assert (X == 1).all() and np.array_equal(y, np.arange(4.0))
