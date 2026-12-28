from itertools import combinations

import pytest
from solution import average, pass_at_k


def test_a_single_attempt_is_the_share_that_passed():
    assert pass_at_k(8, 2, 1) == pytest.approx(0.25)


def test_it_counts_the_choices_with_a_right_one():
    for n, c, k in ((5, 2, 3), (6, 1, 2), (7, 3, 4)):
        passed = [i < c for i in range(n)]
        choices = list(combinations(passed, k))
        assert pass_at_k(n, c, k) == pytest.approx(
            sum(map(any, choices)) / len(choices)
        )


def test_none_right_and_all_right_are_certain():
    assert pass_at_k(10, 0, 5) == 0.0
    assert pass_at_k(10, 10, 1) == 1.0


def test_too_few_failures_to_fill_a_choice():
    assert pass_at_k(10, 8, 3) == 1.0


def test_thousands_of_attempts_do_not_overflow():
    assert pass_at_k(5000, 1, 2500) == pytest.approx(0.5)
    assert pass_at_k(4000, 40, 100) == pytest.approx(1 - 0.99**100, abs=0.01)


def test_on_average_it_is_the_truth():
    for p in (0.03, 0.4, 0.9):
        for n, k in ((5, 5), (12, 4), (40, 10)):
            assert average(pass_at_k, p, n, k) == pytest.approx(1 - (1 - p) ** k)


def test_the_average_weighs_each_result_by_its_probability():
    # Two attempts: c is 0, 1 or 2 with 0.49, 0.42 and 0.09
    assert average(lambda n, c, k: [10, 100, 1000][c], 0.3, 2, 1) == pytest.approx(
        4.9 + 42 + 90
    )


def test_the_natural_estimate_is_too_low():
    plug_in = lambda n, c, k: 1 - (1 - c / n) ** k
    assert average(plug_in, 0.1, 10, 5) < 1 - 0.9**5 - 0.01


def test_an_average_over_many_attempts_works_too():
    assert average(pass_at_k, 0.01, 3000, 50) == pytest.approx(1 - 0.99**50)


def test_impossible_and_certain_tasks_have_an_average():
    assert average(pass_at_k, 0.0, 6, 2) == pytest.approx(0.0)
    assert average(pass_at_k, 1.0, 6, 2) == pytest.approx(1.0)
