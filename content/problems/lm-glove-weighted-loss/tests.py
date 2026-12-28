import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
glove_weight, glove_loss = _module.glove_weight, _module.glove_loss


def _case(V=5, d=3, seed=0):
    """Vectors, biases and a table that is not symmetric and has some zeros."""
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 4, size=(V, V)) * rng.uniform(1, 40, size=(V, V))
    return (
        rng.normal(size=(V, d)),
        rng.normal(size=(V, d)),
        rng.normal(size=V),
        rng.normal(size=V),
        X,
    )


def test_the_weight_rises_and_then_stays_at_one():
    # (25 / 100) ** 0.5 is 0.5, and (1 / 100) ** 0.5 is 0.1.
    got = glove_weight(np.array([0.0, 1.0, 25.0, 100.0, 1e6]), 100, 0.5)
    assert np.allclose(got, [0, 0.1, 0.5, 1, 1])


def test_the_weight_of_a_table_has_its_shape():
    got = glove_weight(np.array([[8, 27, 64], [1, 0, 125]]), 64, 1 / 3)
    assert np.allclose(got, [[0.5, 0.75, 1], [0.25, 0, 1]])


def test_a_single_pair_by_hand():
    # The prediction is 1 * 3 + 2 * (-1) + 0.5 - 0.25 = 1.25, the goal is log 4,
    # and the weight is (4 / 16) ** 0.5.
    W, W_tilde = np.array([[1.0, 2.0], [0.0, 0.0]]), np.array([[7.0, 7.0], [3.0, -1.0]])
    X = np.array([[0.0, 4.0], [0.0, 0.0]])
    got = glove_loss(
        W, W_tilde, np.array([0.5, 8.0]), np.array([9.0, -0.25]), X, 16, 0.5
    )
    assert np.isclose(got, 0.5 * (1.25 - np.log(4)) ** 2)
    assert isinstance(got, float)


def test_vectors_that_fit_the_counts_cost_nothing():
    W, W_tilde, b, b_tilde, _ = _case()
    X = np.exp(W @ W_tilde.T + b[:, None] + b_tilde)
    assert np.isclose(glove_loss(W, W_tilde, b, b_tilde, X, 10, 0.75), 0)


def test_the_loss_is_a_sum_over_all_pairs():
    W, W_tilde, b, b_tilde, X = _case()
    want = 0.0
    for i in range(5):
        for j in range(5):
            if X[i, j] > 0:
                error = W[i] @ W_tilde[j] + b[i] + b_tilde[j] - np.log(X[i, j])
                want += min(X[i, j] / 30, 1) ** 0.75 * error**2
    assert np.isclose(glove_loss(W, W_tilde, b, b_tilde, X, 30, 0.75), want)


def test_no_logarithm_of_zero_is_taken():
    case = _case()
    assert (case[-1] == 0).any()
    with np.errstate(divide="raise", invalid="raise"):
        assert np.isfinite(glove_loss(*case, 30, 0.75))


def test_pairs_that_never_met_do_not_count():
    X = np.zeros((3, 3))
    X[0, 1] = 5
    W, W_tilde, b, b_tilde = np.ones((3, 2)), np.ones((3, 2)), np.ones(3), np.ones(3)
    before = glove_loss(W, W_tilde, b, b_tilde, X, 10, 0.75)
    W[2], W_tilde[0], b[1], b_tilde[2] = (
        1000,
        1000,
        1000,
        1000,
    )  # none of them is in the pair (0, 1)
    assert np.isclose(glove_loss(W, W_tilde, b, b_tilde, X, 10, 0.75), before)


def test_an_empty_table_has_no_loss():
    zeros = (
        np.zeros((3, 2)),
        np.zeros((3, 2)),
        np.zeros(3),
        np.zeros(3),
        np.zeros((3, 3)),
    )
    assert glove_loss(*zeros, 10, 0.75) == 0


def test_a_count_below_one_still_counts():
    # A word at distance 2 adds 1/2, so a pair may have a count of 0.5.
    # The goal is log 0.5.
    X = np.array([[0.5]])
    got = glove_loss(
        np.zeros((1, 1)), np.zeros((1, 1)), np.zeros(1), np.zeros(1), X, 0.5, 0.75
    )
    assert np.isclose(got, np.log(0.5) ** 2)


def test_the_loss_has_no_loop():
    tree = ast.parse(inspect.getsource(glove_loss))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "take all pairs at once"
    )


def test_the_arrays_stay_as_they_were():
    case = _case()
    before = [a.copy() for a in case]
    glove_loss(*case, 30, 0.75)
    assert all(np.array_equal(a, b) for a, b in zip(case, before))
