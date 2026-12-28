import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
bilinear_scores, cpc_loss, mi_bound = mod.bilinear_scores, mod.cpc_loss, mod.mi_bound


def test_each_context_meets_each_continuation():
    rng = np.random.default_rng(0)
    C, W, Z = rng.normal(size=(5, 2)), rng.normal(size=(2, 3)), rng.normal(size=(5, 3))
    got = bilinear_scores(C, W, Z)
    want = [
        [
            sum(C[i, a] * W[a, b] * Z[j, b] for a in range(2) for b in range(3))
            for j in range(5)
        ]
        for i in range(5)
    ]
    assert got.shape == (5, 5) and np.allclose(got, want)


def test_a_loss_by_hand():
    # Row 0: e^0 against 1 + 3. Row 1: 1 against 1 + 1.
    scores = np.array([[0.0, math.log(3)], [0.0, 0.0]])
    assert np.isclose(cpc_loss(scores), (math.log(4) + math.log(2)) / 2)


def test_the_contexts_choose_and_not_the_continuations():
    scores = np.array([[5.0, 5.0, 5.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    assert np.isclose(cpc_loss(scores), math.log(3))
    assert not np.isclose(cpc_loss(scores.T), math.log(3))


def test_scores_that_say_nothing_prove_nothing():
    for N in (2, 10):
        assert np.isclose(mi_bound(np.full((N, N), 7.0)), 0) and isinstance(
            mi_bound(np.zeros((N, N))), float
        )
    assert mi_bound(-3 * np.eye(4)) < 0


def test_the_ceiling_is_the_logarithm_of_the_batch():
    with np.errstate(over="raise", invalid="raise"):
        assert np.isclose(mi_bound(800 * np.eye(16)), math.log(16))
        assert np.isclose(
            cpc_loss(np.array([[-900.0, 900.0], [0.0, 0.0]])), (1800 + math.log(2)) / 2
        )


def test_the_best_scores_come_close_to_the_truth():
    # Two coins that show the same side with probability 0.9:
    # the information is known exactly.
    rng, same = np.random.default_rng(1), 0.9
    truth = math.log(2) + same * math.log(same) + (1 - same) * math.log(1 - same)
    best = np.log(np.array([[same, 1 - same], [1 - same, same]]) / 0.5)
    c = rng.integers(0, 2, size=1500)
    z = np.where(rng.random(1500) < same, c, 1 - c)
    one_hot = np.eye(2)
    bound = mi_bound(bilinear_scores(one_hot[c], best, one_hot[z]))
    assert abs(bound - truth) < 0.04
    assert mi_bound(bilinear_scores(one_hot[c], 3 * best, one_hot[z])) < bound


def test_a_small_batch_proves_little():
    rng = np.random.default_rng(2)
    codes = rng.permutation(1000)
    # Context and continuation determine each other, so the truth is ln 1000 = 6.9.
    for N in (4, 100):
        C = 50 * np.equal.outer(codes[:N], codes[:N])
        assert np.isclose(mi_bound(C.astype(float)), math.log(N))
