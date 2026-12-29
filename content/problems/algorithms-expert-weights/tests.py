import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
follow, solve_game = mod.follow, mod.solve_game


def day_by_day(losses, step):
    """The formula as loops."""
    total, result = [0.0] * losses.shape[1], []
    for row in losses:
        powers = [math.exp(-step * x) for x in total]
        result.append([w / sum(powers) for w in powers])
        total = [x + y for x, y in zip(total, row)]
    return np.array(result)


def value_of(M, p, q):
    return (M @ q).min(), (p @ M).max()


def test_the_first_day_knows_nothing():
    p = follow(np.array([[1.0, 0.0, 0.5, 0.2]]), 0.7)
    assert p.shape == (1, 4) and np.allclose(p, 0.25)


def test_two_advisers_by_hand():
    # With the step ln 2, each cost of 1 halves the weight.
    p = follow(np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]), math.log(2))
    assert np.allclose(p, [[1 / 2, 1 / 2], [1 / 3, 2 / 3], [1 / 5, 4 / 5]])


def test_the_costs_of_the_day_come_too_late():
    losses = np.random.default_rng(0).random((6, 3))
    other = losses.copy()
    other[4:] = 1 - other[4:]
    assert np.allclose(follow(losses, 0.5)[:5], follow(other, 0.5)[:5])
    assert not np.allclose(follow(losses, 0.5)[5], follow(other, 0.5)[5])


def test_random_costs_agree_with_the_loops():
    losses = np.random.default_rng(1).random((40, 5))
    for step in (0.05, 0.5, 3.0):
        assert np.allclose(follow(losses, step), day_by_day(losses, step))


def test_very_large_sums_leave_no_holes():
    losses = np.tile([0.9, 1.0, 0.95], (20_000, 1))
    p = follow(losses, 2.0)
    assert np.isfinite(p).all() and np.allclose(p.sum(axis=1), 1)
    assert np.allclose(p[-1], [1, 0, 0])


def test_an_opponent_cannot_cause_more_than_the_promised_regret():
    # Each day, the adviser with the largest share fails.
    T, n = 1500, 6
    step = math.sqrt(2 * math.log(n) / T)
    losses = np.zeros((T, n))
    for t in range(T):
        w = np.exp(-step * losses[:t].sum(axis=0))
        losses[t, np.argmax(w)] = 1
    paid = (follow(losses, step) * losses).sum()
    best = losses.sum(axis=0).min()
    assert 0 < paid - best <= math.sqrt(2 * T * math.log(n))


def test_the_first_rounds_of_a_game_by_hand():
    M = np.array([[0.0, 1.0], [0.5, 0.25]])
    # Round 1: p is (1/2, 1/2), the columns cost 0.25 and 0.625, so column 1.
    p, q = solve_game(M, 1)
    assert np.allclose(p, [0.5, 0.5]) and np.allclose(q, [0, 1])
    # Round 2: the rows have paid 1 and 0.25, with a step of the root of ln 2.
    p, q = solve_game(M, 2)
    x = 1 / (1 + math.exp(math.sqrt(math.log(2)) * 0.75))
    second = np.array([x, 1 - x])
    answer = np.argmax(second @ M)
    assert np.allclose(p, (np.array([0.5, 0.5]) + second) / 2)
    assert np.allclose(q, (np.eye(2)[1] + np.eye(2)[answer]) / 2)


def test_a_game_of_two_by_two_has_a_known_solution():
    # Both rows cost the same if q = (3/5, 2/5), both columns if p = (1/5, 4/5).
    M = np.array([[0.0, 1.0], [0.5, 0.25]])
    p, q = solve_game(M, 20_000)
    assert np.allclose(p, [1 / 5, 4 / 5], atol=0.03)
    assert np.allclose(q, [3 / 5, 2 / 5], atol=0.03)
    low, high = value_of(M, p, q)
    assert low <= 0.4 + 1e-9 and high >= 0.4 - 1e-9 and high - low < 0.01


def test_the_gap_keeps_its_promise_for_any_shape():
    rng = np.random.default_rng(2)
    for n, m in ((2, 7), (6, 3), (10, 10)):
        M = rng.random((n, m))
        for rounds in (50, 1000):
            p, q = solve_game(M, rounds)
            assert p.shape == (n,) and q.shape == (m,)
            assert np.isclose(p.sum(), 1) and np.isclose(q.sum(), 1)
            low, high = value_of(M, p, q)
            assert -1e-12 <= high - low <= math.sqrt(2 * math.log(n) / rounds)


def test_a_single_row_leaves_no_choice():
    p, q = solve_game(np.array([[0.2, 0.9, 0.9]]), 10)
    assert np.allclose(p, [1]) and np.allclose(q, [0, 1, 0])


def test_the_tables_stay_as_they_were():
    M = np.random.default_rng(3).random((4, 3))
    before = M.copy()
    follow(M, 0.3)
    solve_game(M, 20)
    assert np.array_equal(M, before)
