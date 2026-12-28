import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
doubly_stochastic_penalty, penalty_gradient = (
    _module.doubly_stochastic_penalty,
    _module.penalty_gradient,
)


def weights(scores):
    return np.array(
        [[math.exp(s) / sum(math.exp(r) for r in row) for s in row] for row in scores]
    )


def test_a_place_for_each_word_costs_nothing():
    got = doubly_stochastic_penalty(np.eye(3)[[2, 0, 1]])
    assert got == 0 and type(got) is float


def test_a_place_that_is_forgotten_and_one_that_is_stared_at():
    # Three words, all at place 0 of 2: (1 - 3)^2 + (1 - 0)^2.
    assert doubly_stochastic_penalty(np.array([[1.0, 0.0]] * 3)) == 5


def test_the_sum_goes_over_the_words():
    alpha = np.array([[0.5, 0.25, 0.25], [0.1, 0.6, 0.3]])
    assert np.isclose(doubly_stochastic_penalty(alpha), 0.4**2 + 0.15**2 + 0.45**2)


def test_equal_shares_are_the_least_that_is_possible():
    T, L = 5, 12
    least = L * (1 - T / L) ** 2
    assert np.isclose(doubly_stochastic_penalty(np.full((T, L), 1 / L)), least)
    rng = np.random.default_rng(0)
    assert all(
        doubly_stochastic_penalty(weights(rng.normal(size=(T, L)))) > least
        for _ in range(20)
    )


def test_the_gradient_agrees_with_small_differences():
    for shape in ((3, 5), (6, 2), (1, 4)):
        scores = np.random.default_rng(1).normal(size=shape)
        grad = penalty_gradient(scores)
        assert grad.shape == shape
        for index in np.ndindex(shape):
            step = np.zeros(shape)
            step[index] = 1e-6
            up, down = (
                doubly_stochastic_penalty(weights(scores + s * step)) for s in (1, -1)
            )
            assert np.isclose(grad[index], (up - down) / 2e-6, atol=1e-6)


def test_each_row_of_the_gradient_adds_up_to_zero():
    grad = penalty_gradient(np.random.default_rng(2).normal(size=(4, 7)))
    assert np.allclose(grad.sum(axis=1), 0) and np.abs(grad).max() > 0.01


def test_descent_shares_out_the_places():
    scores = np.random.default_rng(3).normal(size=(5, 5)) + np.array([3.0, 0, 0, 0, 0])
    before = doubly_stochastic_penalty(weights(scores))
    for _ in range(3000):
        scores = scores - 0.5 * penalty_gradient(scores)
    assert before > 2 and doubly_stochastic_penalty(weights(scores)) < 0.01


def test_large_scores_and_unchanged_input():
    scores = np.array([[1000.0, 0.0], [1000.0, 1000.0]])
    with np.errstate(over="raise", invalid="raise"):
        grad = penalty_gradient(scores)
    # Weights (1, 0) and (1/2, 1/2): coverage 1.5 and 0.5, slopes 1 and -1.
    assert np.allclose(grad, [[0, 0], [0.5, -0.5]]) and scores.tolist() == [
        [1000, 0],
        [1000, 1000],
    ]
