import math
from itertools import combinations

import pytest

from _load import load_solution

_module = load_solution(__file__)
pass_hat_k, pass_at_k = _module.pass_hat_k, _module.pass_at_k
mean_pass_hat_k = _module.mean_pass_hat_k


def test_one_run_is_the_success_rate():
    assert math.isclose(pass_hat_k(10, 7, 1), 0.7) and math.isclose(
        pass_at_k(10, 7, 1), 0.7
    )


def test_two_runs_by_hand():
    # 5 runs have 10 pairs. With 3 successes, 3 pairs are all good and 1
    # pair is all bad.
    assert math.isclose(pass_hat_k(5, 3, 2), 0.3) and math.isclose(
        pass_at_k(5, 3, 2), 0.9
    )


def test_all_choices_counted_one_by_one():
    for c in range(8):
        runs = [True] * c + [False] * (7 - c)
        for k in range(1, 8):
            draws = list(combinations(runs, k))
            assert math.isclose(
                pass_hat_k(7, c, k), sum(map(all, draws)) / len(draws), abs_tol=1e-12
            )
            assert math.isclose(
                pass_at_k(7, c, k), sum(map(any, draws)) / len(draws), abs_tol=1e-12
            )


def test_the_estimates_are_right_on_average():
    # All outcomes of 6 runs with a true rate of 0.3,
    # each weighted with its probability.
    n, p = 6, 0.3
    for k in (1, 2, 4):
        chances = [math.comb(n, c) * p**c * (1 - p) ** (n - c) for c in range(n + 1)]
        assert math.isclose(
            sum(w * pass_hat_k(n, c, k) for c, w in enumerate(chances)), p**k
        )
        assert math.isclose(
            sum(w * pass_at_k(n, c, k) for c, w in enumerate(chances)), 1 - (1 - p) ** k
        )


def test_only_successes_and_only_failures():
    assert pass_hat_k(8, 8, 5) == 1 and pass_at_k(8, 8, 5) == 1
    assert pass_hat_k(8, 0, 5) == 0 and pass_at_k(8, 0, 5) == 0


def test_too_few_successes_or_failures():
    assert pass_hat_k(8, 2, 3) == 0
    # Only 2 runs failed, so 3 of them always hold a success.
    assert pass_at_k(8, 6, 3) == 1


def test_more_runs_than_there_are():
    for function in (pass_hat_k, pass_at_k):
        with pytest.raises(ValueError):
            function(3, 3, 4)
        with pytest.raises(ValueError):
            function(3, 0, 4)


def test_many_runs_come_close_to_the_power():
    assert math.isclose(pass_hat_k(100_000, 90_000, 8), 0.9**8, rel_tol=1e-3)
    assert math.isclose(pass_at_k(100_000, 10_000, 8), 1 - 0.9**8, rel_tol=1e-3)


def test_the_mean_is_over_tasks():
    # Always and never: 1/2. Thrown together, 4 of 8 runs would give 6/28.
    assert math.isclose(mean_pass_hat_k([4, 4], [4, 0], 2), 0.5)


def test_every_task_counts_the_same():
    assert math.isclose(mean_pass_hat_k([100, 2], [0, 2], 2), 0.5)
    assert math.isclose(
        mean_pass_hat_k([5, 4, 3], [3, 2, 3], 2), (3 / 10 + 1 / 6 + 1) / 3
    )
