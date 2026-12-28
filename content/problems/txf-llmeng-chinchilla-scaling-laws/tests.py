import math

import pytest

from _load import load_solution

mod = load_solution(__file__)
tokens_for, cheapest_size = mod.tokens_for, mod.cheapest_size
SIZES = [1e8 * 1.05**k for k in range(200)]


def loss(N, D):
    return 1.69 + 406.4 / N**0.34 + 410.7 / D**0.28


def test_the_tokens_lead_to_the_loss():
    for N in (1e9, 7e9, 7e10):
        for target in (2.4, 2.2):
            D = tokens_for(N, target)
            assert math.isclose(loss(N, D), target)


def test_a_larger_model_needs_fewer_tokens():
    got = [tokens_for(N, 2.2) for N in (3e9, 1e10, 1e11)]
    assert got[0] > got[1] > got[2]


def test_a_model_that_is_too_small_never_gets_there():
    assert tokens_for(1e8, 2.0) == math.inf
    N = (406.4 / 0.31) ** (1 / 0.34)
    assert (
        tokens_for(N * 0.999, 2.0) == math.inf and tokens_for(N * 1.01, 2.0) < math.inf
    )


def test_the_whole_life_is_counted():
    for used in (0, 1e12, 1e14, 1e16):
        got = cheapest_size(2.2, used, SIZES)
        costs = {N: 6 * N * tokens_for(N, 2.2) + 2 * N * used for N in SIZES}
        assert math.isclose(costs[got], min(costs.values()))


def test_the_more_use_the_smaller_the_model():
    got = [cheapest_size(2.2, used, SIZES) for used in (0, 1e13, 1e14, 1e15)]
    assert got[0] > got[1] > got[2] > got[3]


def test_without_any_use_it_is_the_best_split_of_the_training():
    N = cheapest_size(2.2, 0, SIZES)
    C = 6 * N * tokens_for(N, 2.2)
    ideal = ((0.34 * 406.4) / (0.28 * 410.7) * (C / 6) ** 0.28) ** (1 / 0.62)
    assert abs(math.log(N / ideal)) < 0.06


def test_a_goal_out_of_reach_is_refused():
    with pytest.raises(ValueError):
        cheapest_size(1.7, 0, [1e8, 1e9])
