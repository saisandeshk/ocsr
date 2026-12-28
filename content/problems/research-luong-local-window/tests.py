import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
expected_place, local_attention = _module.expected_place, _module.local_attention


def by_hand(h, H, p, D, W):
    scores = {}
    for s, row in enumerate(H):
        if abs(s - p) <= D:
            scores[s] = sum(
                h[i] * W[i, j] * row[j] for i in range(len(h)) for j in range(len(row))
            )
    total = sum(math.exp(v) for v in scores.values())
    return [
        math.exp(scores[s]) / total * math.exp(-((s - p) ** 2) / (2 * (D / 2) ** 2))
        if s in scores
        else 0.0
        for s in range(len(H))
    ]


def test_equal_words_within_the_window():
    # No difference in the scores: a third each, times the bell with the spread 1/2.
    _, weights = local_attention(np.zeros(2), np.ones((6, 2)), p=2, D=1)
    assert np.allclose(weights, [0, math.exp(-2) / 3, 1 / 3, math.exp(-2) / 3, 0, 0])


def test_the_context_is_the_weighted_sum():
    H = np.array([[1.0, 0.0, 2.0], [0.0, 4.0, 0.0], [9.0, 9.0, 9.0]])
    context, weights = local_attention(np.zeros(3), H, p=0.5, D=1)
    assert np.allclose(weights, [0.5 * math.exp(-0.5)] * 2 + [0]) and np.allclose(
        context, weights @ H
    )


def test_a_matrix_compares_vectors_of_different_length():
    rng = np.random.default_rng(0)
    h, H, W = rng.normal(size=3), rng.normal(size=(9, 5)), rng.normal(size=(3, 5))
    for p, D in ((4.0, 2), (0.3, 3), (8.9, 2.5), (5.5, 100)):
        context, weights = local_attention(h, H, p, D, W)
        assert context.shape == (5,) and np.allclose(weights, by_hand(h, H, p, D, W))


def test_without_a_matrix_it_is_the_dot_product():
    rng = np.random.default_rng(1)
    h, H = rng.normal(size=4), rng.normal(size=(6, 4))
    for got, want in zip(
        local_attention(h, H, 2.6, 2), local_attention(h, H, 2.6, 2, np.eye(4))
    ):
        assert np.allclose(got, want)


def test_a_loud_word_outside_takes_nothing_away():
    H = np.zeros((7, 1))
    quiet = local_attention(np.ones(1), H, 2, 2)[1]
    H[6] = 50.0
    loud = local_attention(np.ones(1), H, 2, 2)[1]
    assert np.allclose(quiet, loud) and loud[6] == 0


def test_large_scores_do_not_overflow():
    H = np.array([[1000.0], [999.0], [5000.0]])
    with np.errstate(over="raise", invalid="raise"):
        _, weights = local_attention(np.ones(1), H, 0, 1)
    assert np.allclose(
        weights, [1 / (1 + math.exp(-1)), math.exp(-2) / (1 + math.e), 0]
    )


def test_the_place_lies_inside_the_sentence():
    assert np.isclose(expected_place(np.zeros(3), np.ones((3, 2)), np.ones(2), 20), 10)
    # tanh(1 * 0.5) = 0.46212 and tanh(-2 * 0.5) = -0.76159, weighted with 3 and 1.
    got = expected_place(
        np.array([0.5]), np.array([[1.0, -2.0]]), np.array([3.0, 1.0]), 8
    )
    assert (
        np.isclose(got, 8 / (1 + math.exp(-(3 * math.tanh(0.5) - math.tanh(1)))))
        and type(got) is float
    )
    assert (
        expected_place(np.array([9.0]), np.array([[9.0]]), np.array([-20.0]), 8) < 0.001
    )


def test_what_is_passed_in_stays():
    h, H, W = np.ones(2), np.ones((4, 3)), np.ones((2, 3))
    local_attention(h, H, 1, 1, W)
    assert (h == 1).all() and (H == 1).all() and (W == 1).all()
