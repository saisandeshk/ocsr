import math

import numpy as np

from _load import load_solution

NormGuard = load_solution(__file__).NormGuard


def flagged(guard, norms):
    return [i for i, g in enumerate(norms) if guard.check(float(g))]


def some(n, seed=0, spread=0.2):
    return np.exp(np.random.default_rng(seed).normal(0, spread, n))


def test_quiet_norms_pass():
    assert flagged(NormGuard(), some(500)) == []


def test_a_sudden_peak_is_flagged():
    norms = some(200)
    norms[150] *= 30
    assert flagged(NormGuard(), norms) == [150]


def test_nothing_is_flagged_during_the_warmup():
    norms = some(30)
    norms[[5, 19]] *= 100
    assert flagged(NormGuard(), norms) == []
    norms = some(30)
    norms[20] *= 100
    assert flagged(NormGuard(), norms) == [20]
    assert flagged(NormGuard(warmup=3), [1.0, 1.1, 0.9, 50.0]) == [3]


def test_broken_numbers_are_always_flagged():
    guard = NormGuard()
    assert guard.check(math.inf) and guard.check(math.nan)
    assert flagged(guard, some(100)) == [] and guard.check(math.nan)


def test_a_flagged_norm_is_not_learned():
    norms = some(300)
    norms[100:130] *= 1000
    assert flagged(NormGuard(), norms) == list(range(100, 130))


def test_the_limit_follows_the_run():
    norms = np.geomspace(100, 0.01, 2000) * some(2000)
    norms[1900] *= 8
    assert flagged(NormGuard(), norms) == [1900] and norms[1900] < 1


def test_unusually_short_gradients_are_fine():
    norms = some(100)
    norms[60] /= 1000
    assert flagged(NormGuard(), norms) == []


def test_a_run_that_never_changes_is_not_unusual():
    # The mean is the logarithm of 2 and the variance 0: x is not above the limit.
    assert flagged(NormGuard(warmup=3), [2.0] * 10) == []


def test_a_norm_of_zero_changes_nothing():
    a, b = NormGuard(), NormGuard()
    norms = some(60)
    norms[50] *= 2.4
    with_zeros = [g for x in norms for g in (0.0, x)]
    assert [i // 2 for i in flagged(a, with_zeros)] == flagged(b, norms)


def test_mean_and_variance_follow_the_formula():
    # x = 0, 1, 1 with the rate 0.5: m = 0, 0.5, 0.75 and v = 0, 0.25, 0.1875.
    border = 0.75 + 2 * math.sqrt(0.1875)
    for x, want in ((border - 1e-6, False), (border + 1e-6, True)):
        guard = NormGuard(rate=0.5, limit=2.0, warmup=3)
        assert flagged(guard, [1.0, math.e, math.e]) == []
        assert guard.check(math.exp(x)) is want
