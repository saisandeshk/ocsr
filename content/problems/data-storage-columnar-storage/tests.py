import random
import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
encode, group_sum = mod.encode, mod.group_sum


def test_equal_neighbors_become_one_run():
    assert encode(["a", "a", "b", "b", "b", "c"]) == [("a", 2), ("b", 3), ("c", 1)]


def test_a_value_that_comes_back_begins_a_new_run():
    assert encode([1, 1, 0, 1]) == [(1, 2), (0, 1), (1, 1)]


def test_the_two_shortest_columns():
    assert encode([]) == [] and encode([7]) == [(7, 1)]


def test_none_is_a_value_like_any_other():
    assert encode([None, None, 0]) == [(None, 2), (0, 1)]


def test_the_runs_unfold_to_the_column():
    rng = random.Random(0)
    column = [rng.choice("aab") for _ in range(500)]
    runs = encode(column)
    assert [v for v, n in runs for _ in range(n)] == column
    assert all(a[0] != b[0] for a, b in zip(runs, runs[1:]))


def test_each_run_takes_its_own_piece_of_the_amounts():
    got = group_sum(
        [("x", 2), ("y", 1), ("z", 3)], np.array([1.0, 2.0, 30.0, 4.0, 5.0, 6.0])
    )
    assert got == {"x": 3.0, "y": 30.0, "z": 15.0}


def test_several_runs_of_a_value_are_added():
    got = group_sum(
        [("x", 1), ("y", 1), ("x", 2), ("y", 1)], np.array([1.0, 10.0, 2.0, 3.0, 20.0])
    )
    assert got == {"x": 6.0, "y": 30.0}


def test_the_sums_are_ordinary_floats():
    got = group_sum([("x", 2)], np.array([1, 2]))
    assert type(got["x"]) is float and group_sum([], np.array([])) == {}


def test_nothing_that_was_passed_in_is_changed():
    values, runs, amounts = ["a", "a"], [("a", 2)], np.array([1.0, 2.0])
    encode(values), group_sum(runs, amounts)
    assert (
        values == ["a", "a"] and runs == [("a", 2)] and amounts.tolist() == [1.0, 2.0]
    )


def test_five_million_rows_in_a_hundred_runs():
    runs = [(n % 7, 50_000) for n in range(100)]
    amounts = np.ones(5_000_000)
    began = time.thread_time()
    got = group_sum(runs, amounts)
    assert time.thread_time() - began < 0.3, "is every row looked at in a loop?"
    assert got == {k: 50_000.0 * len(range(k, 100, 7)) for k in range(7)}
