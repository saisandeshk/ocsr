import itertools
import math
import random

from _load import load_solution

mod = load_solution(__file__)
expected_cost, best_order, chance_of_success = (
    mod.expected_cost,
    mod.best_order,
    mod.chance_of_success,
)


def test_the_second_try_is_paid_only_if_the_first_fails():
    assert (
        expected_cost([("a", 10, 0.75), ("b", 100, 0.5)]) == 35
        and expected_cost([]) == 0
    )


def test_a_sure_option_ends_the_list():
    assert expected_cost([("a", 4, 1.0), ("b", 1000, 0.5)]) == 4


def test_the_cost_agrees_with_many_games():
    rng = random.Random(0)
    order = [("a", 1, 0.3), ("b", 2, 0.5), ("c", 7, 0.4)]
    total = 0
    for _ in range(40_000):
        for _, cost, chance in order:
            total += cost
            if rng.random() < chance:
                break
    assert math.isclose(total / 40_000, expected_cost(order), rel_tol=0.02)


def test_cost_per_success_decides():
    options = [("dear", 9, 0.9), ("cheap", 1, 0.05), ("good", 3, 0.5)]
    assert [n for n, *_ in best_order(options)] == ["good", "dear", "cheap"]


def test_no_other_order_is_cheaper():
    rng = random.Random(1)
    for _ in range(80):
        options = [
            (str(i), rng.uniform(1, 20), rng.choice([rng.random(), 0.0, 1.0, 0.5]))
            for i in range(5)
        ]
        best = min(expected_cost(list(p)) for p in itertools.permutations(options))
        got = best_order(options)
        assert sorted(got) == sorted(options) and math.isclose(expected_cost(got), best)


def test_what_never_works_comes_last():
    assert [
        n for n, *_ in best_order([("never", 0.01, 0.0), ("rarely", 99, 0.01)])
    ] == ["rarely", "never"]


def test_equal_options_keep_their_order():
    options = [("x", 2, 0.5), ("y", 4, 1.0), ("z", 1, 0.25)]
    assert best_order(options) == options and options[0][0] == "x"


def test_the_chance_that_one_of_them_works():
    assert math.isclose(
        chance_of_success([("a", 1, 0.5), ("b", 1, 0.5), ("c", 1, 0.2)]), 0.8
    )
    assert (
        chance_of_success([]) == 0
        and chance_of_success([("a", 1, 1.0), ("b", 1, 0.1)]) == 1
    )
