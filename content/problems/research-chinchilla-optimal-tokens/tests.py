import math

from _load import load_solution

mod = load_solution(__file__)
best_split, loss = mod.best_split, mod.loss


def by_formula(C):
    return ((0.34 * 406.4) / (0.28 * 410.7) * (C / 6) ** 0.28) ** (1 / 0.62)


def test_the_whole_budget_is_spent():
    for C in (1e18, 1e22, 1e25):
        N, D = best_split(C)
        assert math.isclose(6 * N * D, C, rel_tol=1e-9)


def test_the_size_is_that_of_the_formula():
    for C in (1e17, 1e20, 3e23, 1e26):
        assert math.isclose(best_split(C)[0], by_formula(C), rel_tol=1e-3)


def test_no_other_split_has_a_lower_loss():
    C = 1e22
    N, D = best_split(C)
    for factor in (0.1, 0.5, 0.9, 0.99, 1.01, 1.1, 2, 10):
        assert loss(N, D) < loss(N * factor, D / factor) + 1e-12


def test_weights_and_tokens_grow_together():
    (n1, d1), (n2, d2) = best_split(1e21), best_split(1e22)
    assert 2.7 < n2 / n1 < 2.9 and 3.5 < d2 / d1 < 3.6


def test_more_budget_never_hurts():
    losses = [loss(*best_split(10.0**k)) for k in range(17, 27)]
    assert all(a > b for a, b in zip(losses, losses[1:])) and losses[-1] > 1.69


def test_a_giant_that_has_read_little_loses():
    # Gopher: 280 billion weights, 300 billion tokens.
    assert loss(*best_split(6 * 280e9 * 300e9)) < loss(280e9, 300e9) - 0.05
