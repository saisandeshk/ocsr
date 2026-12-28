import math
import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
best_judge, value, jensen_shannon = mod.best_judge, mod.value, mod.jensen_shannon


def random_pair(seed, n=6):
    rng = np.random.default_rng(seed)
    p, q = rng.random((2, n))
    p[0] = q[1] = 0.0
    return p / p.sum(), q / q.sum()


def test_the_share_of_real_ones():
    got = best_judge(np.array([0.3, 0.7, 0.0]), np.array([0.1, 0.7, 0.2]))
    assert np.allclose(got, [0.75, 0.5, 0.0])


def test_where_nothing_occurs_the_judge_says_one_half():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = best_judge(np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0]))
    assert got.tolist() == [1.0, 0.5, 0.0]


def test_the_value_by_hand():
    got = value(np.array([0.5, 0.25]), np.array([0.4, 0.6]), np.array([0.9, 0.1]))
    want = (
        0.4 * math.log(0.5)
        + 0.6 * math.log(0.25)
        + 0.9 * math.log(0.5)
        + 0.1 * math.log(0.75)
    )
    assert type(got) is float and math.isclose(got, want)


def test_a_probability_of_zero_costs_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert (
            value(np.array([1.0, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0]))
            == 0.0
        )


def test_certain_and_wrong_is_infinitely_bad():
    p, q = np.array([0.5, 0.5]), np.array([0.0, 1.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert (
            value(np.array([0.0, 0.5]), p, q) == -math.inf
            and value(np.array([0.5, 1.0]), p, q) == -math.inf
        )


def test_no_other_judge_collects_more():
    rng = np.random.default_rng(0)
    p, q = random_pair(1)
    best = best_judge(p, q)
    for _ in range(50):
        other = np.clip(best + rng.normal(size=6) * 0.05, 0.001, 0.999)
        assert value(other, p, q) < value(best, p, q)


def test_the_distance_agrees_with_its_definition():
    for seed in range(5):
        p, q = random_pair(seed)
        m = (p + q) / 2
        kl = lambda a: sum(x * math.log(x / y) for x, y in zip(a, m) if x > 0)
        assert math.isclose(jensen_shannon(p, q), (kl(p) + kl(q)) / 2)
        assert math.isclose(jensen_shannon(p, q), jensen_shannon(q, p))


def test_from_zero_to_ln_two():
    p = np.array([0.2, 0.8, 0.0, 0.0])
    assert abs(jensen_shannon(p, p)) < 1e-12
    for far in ([0, 0, 0.5, 0.5], [0, 0, 0, 1.0]):
        assert math.isclose(jensen_shannon(p, np.array(far)), math.log(2))


def test_the_best_judge_collects_what_the_distance_says():
    for seed in range(5):
        p, q = random_pair(seed)
        assert math.isclose(
            value(best_judge(p, q), p, q), 2 * jensen_shannon(p, q) - math.log(4)
        )


def test_a_tiny_probability_does_not_break_the_distance():
    # The best judge is rounded to 1 at the first place,
    # though forged pictures occur there.
    p, q = np.array([1.0, 0.0]), np.array([1e-20, 1.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert math.isclose(jensen_shannon(p, q), math.log(2))


def test_the_probabilities_stay_as_they_were():
    p, q = random_pair(3)
    before = p.copy(), q.copy()
    jensen_shannon(p, q)
    assert np.array_equal(p, before[0]) and np.array_equal(q, before[1])
