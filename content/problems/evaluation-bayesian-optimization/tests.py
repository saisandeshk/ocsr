import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
ei, search = mod.expected_improvement, mod.search


def test_at_the_best_score_only_the_scatter_counts():
    assert np.allclose(
        ei(np.array([3.0, 3.0]), np.array([1.0, 2.0]), 3.0),
        np.array([1, 2]) / math.sqrt(2 * math.pi),
    )


def test_a_known_score_needs_no_formula():
    with np.errstate(all="raise"):
        got = ei(np.array([5.0, 1.0, 2.0]), np.zeros(3), 2.0)
    assert np.allclose(got, [3, 0, 0])


def test_known_and_unknown_candidates_stand_side_by_side():
    with np.errstate(divide="raise", invalid="raise"):
        got = ei(np.array([1.0, 1.0]), np.array([0.0, 1.0]), 0.0)
    assert np.isclose(got[0], 1) and np.isclose(got[1], 1.0833154705876864)


def test_it_is_the_mean_gain_of_many_draws():
    rng = np.random.default_rng(0)
    for mean, std, best in ((0.0, 1.0, 1.0), (2.0, 0.5, 1.5), (-1.0, 3.0, 0.0)):
        draws = np.maximum(rng.normal(mean, std, 400_000) - best, 0).mean()
        assert abs(ei(np.array([mean]), np.array([std]), best)[0] - draws) < 0.01


def test_a_higher_mean_and_more_doubt_both_help():
    assert np.all(np.diff(ei(np.linspace(-2, 2, 9), np.full(9, 0.7), 0.5)) > 0)
    assert np.all(np.diff(ei(np.full(9, -0.5), np.linspace(0.1, 3, 9), 0.5)) > 0)


def test_the_search_begins_with_what_was_given():
    order = search(lambda x: -((x - 0.3) ** 2), np.linspace(0, 1, 21), [20, 0], 4)
    assert (
        order[:2] == [20, 0]
        and len(order) == 6
        and all(isinstance(i, int) for i in order)
    )


def test_no_candidate_is_run_twice():
    calls = []

    def score(x):
        calls.append(x)
        return 1.0

    grid = np.linspace(0, 1, 9)
    order = search(score, grid, [4], 8)
    assert sorted(order) == list(range(9)) and np.allclose(calls, grid[order])
    # At last nothing promises a gain any more: the EI of those left is 0 or nearly so.
    order = search(lambda x: x, np.linspace(0, 1, 41), [0], 40)
    assert sorted(order) == list(range(41))


def test_the_list_that_was_passed_in_stays():
    begin = [0, 10]
    search(lambda x: x, np.linspace(0, 1, 21), begin, 3)
    assert begin == [0, 10]


def test_each_round_takes_the_largest_gain():
    grid = np.linspace(0, 1, 41)
    score = lambda x: math.sin(9 * x) + x
    order = search(score, grid, [0, 40], 6)
    for k in range(2, len(order)):
        known = order[:k]
        y = np.array([score(grid[i]) for i in known])
        mean, std = mod.posterior(grid[known], y, grid)
        gain = ei(mean, std, y.max())
        gain[known] = -1
        assert gain[order[k]] >= gain.max() - 1e-12


def test_a_few_runs_find_the_top():
    grid = np.linspace(0, 1, 201)
    score = lambda x: math.exp(-((x - 0.62) ** 2) / 0.02)
    order = search(score, grid, [0, 100, 200], 7)
    assert max(score(grid[i]) for i in order) > 0.99
