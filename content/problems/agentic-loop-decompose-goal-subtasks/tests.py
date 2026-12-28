import random

import pytest

from _load import load_solution

_module = load_solution(__file__)
order_subtasks, parallel_waves = _module.order_subtasks, _module.parallel_waves


def test_without_pairs_the_list_is_the_plan():
    assert order_subtasks(["y", "z", "x"], []) == ["y", "z", "x"]
    assert parallel_waves(["y", "z", "x"], []) == [["y", "z", "x"]]
    assert order_subtasks([], []) == [] and parallel_waves([], []) == []


def test_a_chain_that_is_listed_backwards():
    pairs = [("a", "b"), ("b", "c")]
    assert order_subtasks(["c", "b", "a"], pairs) == ["a", "b", "c"]
    assert parallel_waves(["c", "b", "a"], pairs) == [["a"], ["b"], ["c"]]


def test_a_plan_shaped_like_a_diamond():
    pairs = [("start", "right"), ("start", "left"), ("left", "end"), ("right", "end")]
    assert order_subtasks(["end", "left", "right", "start"], pairs) == [
        "start",
        "left",
        "right",
        "end",
    ]
    assert parallel_waves(["end", "left", "right", "start"], pairs) == [
        ["start"],
        ["left", "right"],
        ["end"],
    ]


def test_one_worker_looks_from_the_front_again():
    # After b, a is ready and stands before c in the list,
    # although c was ready all the time.
    assert order_subtasks(["a", "b", "c"], [("b", "a")]) == ["b", "a", "c"]
    assert parallel_waves(["a", "b", "c"], [("b", "a")]) == [["b", "c"], ["a"]]


def test_two_chains_side_by_side():
    names, pairs = ["a1", "b1", "a2", "b2"], [("a1", "a2"), ("b1", "b2")]
    assert order_subtasks(names, pairs) == names
    assert parallel_waves(names, pairs) == [["a1", "b1"], ["a2", "b2"]]


def test_a_short_way_does_not_make_a_subtask_early():
    # d waits for a directly, and also for c, which comes later.
    pairs = [("a", "d"), ("a", "b"), ("b", "c"), ("c", "d")]
    assert parallel_waves(["d", "c", "b", "a"], pairs) == [["a"], ["b"], ["c"], ["d"]]


def test_a_pair_that_comes_twice():
    pairs = [("a", "b"), ("a", "b")]
    assert order_subtasks(["b", "a"], pairs) == ["a", "b"]
    assert parallel_waves(["b", "a"], pairs) == [["a"], ["b"]]


@pytest.mark.parametrize("function", [order_subtasks, parallel_waves])
def test_a_plan_that_cannot_work(function):
    with pytest.raises(ValueError):
        function(["a", "b", "c"], [("b", "c"), ("c", "b")])
    with pytest.raises(ValueError):
        function(["a"], [("a", "a")])
    with pytest.raises(ValueError):
        function(["a"], [("a", "missing")])
    with pytest.raises(ValueError):
        function(["a"], [("missing", "a")])


def test_random_plans_keep_every_promise():
    rng = random.Random(0)
    for _ in range(50):
        hidden = [f"t{i}" for i in range(12)]
        pairs = [
            (hidden[i], hidden[j])
            for i in range(12)
            for j in range(i + 1, 12)
            if rng.random() < 0.2
        ]
        names = rng.sample(hidden, 12)
        order, waves = order_subtasks(names, pairs), parallel_waves(names, pairs)
        level = {name: w for w, wave in enumerate(waves) for name in wave}
        assert sorted(order) == sorted(names) == sorted(level)
        assert all(
            order.index(a) < order.index(b) and level[a] < level[b] for a, b in pairs
        )
        # Nobody waits longer than needed: each wave needs something
        # from the one before it.
        assert all(
            any(b == name and level[a] == level[name] - 1 for a, b in pairs)
            for name in names
            if level[name]
        )


def test_both_arguments_stay_as_they_were():
    names, pairs = ["b", "a"], [("a", "b")]
    order_subtasks(names, pairs)
    parallel_waves(names, pairs)
    assert names == ["b", "a"] and pairs == [("a", "b")]
