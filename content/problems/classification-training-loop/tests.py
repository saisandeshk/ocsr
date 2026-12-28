import numpy as np

from _load import load_solution

train_logistic_regression = load_solution(__file__).train_logistic_regression

HOURS = np.array([[0.5], [1.0], [1.5], [2.0], [2.5], [3.0], [3.5], [4.0]])
PASSED = np.array([0, 0, 0, 1, 0, 1, 1, 1])


def probabilities(X, weight, bias):
    return 1 / (1 + np.exp(-(X @ weight[0] + bias[0])))


def test_without_an_epoch_nothing_is_learned():
    weight, bias = train_logistic_regression(HOURS, PASSED, lr=0.5, epochs=0)
    assert np.array_equal(weight, [[0.0]]) and np.array_equal(bias, [0.0])


def test_the_first_step_by_hand():
    # At the start every probability is one half.
    # The errors are 0.5 for the zeros and -0.5 for the ones.
    weight, bias = train_logistic_regression(HOURS, PASSED, lr=0.5, epochs=1)
    assert np.allclose(weight, [[0.5 * (12.5 - 5.5) / 2 / 8]]) and np.allclose(
        bias, [0.0]
    )


def test_the_result_has_the_shapes_of_a_linear_layer():
    X = np.random.default_rng(0).normal(size=(10, 4))
    weight, bias = train_logistic_regression(X, np.arange(10) % 2, lr=0.1, epochs=3)
    assert weight.shape == (1, 4) and bias.shape == (1,)


def test_it_ends_where_scikit_learn_does():
    # From LogisticRegression without a price on the weights.
    weight, bias = train_logistic_regression(HOURS, PASSED, lr=0.5, epochs=20000)
    assert np.allclose(weight, [[2.5646]], atol=1e-3) and np.allclose(
        bias, [-5.7703], atol=1e-3
    )


def test_at_the_end_the_mean_probability_is_the_share_of_ones():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(60, 2))
    y = (
        rng.random(60) < probabilities(X, np.array([[1.0, -2.0]]), np.array([-1.0]))
    ).astype(int)
    weight, bias = train_logistic_regression(X, y, lr=1.0, epochs=5000)
    p = probabilities(X, weight, bias)
    assert np.isclose(p.mean(), y.mean()) and np.allclose(X.T @ (p - y), 0, atol=1e-6)


def test_it_finds_the_direction_that_matters():
    rng = np.random.default_rng(2)
    X = np.vstack(
        [rng.normal(size=(50, 2)) + [2, 0], rng.normal(size=(50, 2)) - [2, 0]]
    )
    y = np.repeat([1, 0], 50)
    weight, bias = train_logistic_regression(X, y, lr=0.3, epochs=500)
    assert weight[0, 0] > 5 * abs(weight[0, 1])
    assert np.mean((probabilities(X, weight, bias) > 0.5) == y) > 0.95


def test_classes_without_overlap_let_the_weights_grow_and_grow():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    sizes = [
        train_logistic_regression(HOURS, y, lr=0.5, epochs=n)[0][0, 0]
        for n in (100, 1000, 5000)
    ]
    assert sizes == sorted(sizes) and sizes[-1] > 4 * sizes[0]


def test_the_data_are_left_as_they_were():
    X, y = HOURS.copy(), PASSED.copy()
    train_logistic_regression(X, y, lr=0.5, epochs=5)
    assert np.array_equal(X, HOURS) and np.array_equal(y, PASSED)
