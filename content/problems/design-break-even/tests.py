import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
cheapest, least_regret = mod.cheapest, mod.least_regret
INF = float("inf")


def test_two_plans_and_the_point_between_them():
    assert cheapest({"big": (100, 1), "small": (0, 5)}) == [
        ("small", 0, 25),
        ("big", 25, INF),
    ]


def test_one_plan_is_always_the_cheapest():
    assert cheapest({"only": (7, 3)}) == [("only", 0, INF)]
    plans = {"bad": (10, 5), "good": (10, 4), "worse": (30, 4.5)}
    # At a load of 0, bad and good cost the same. That is a single point.
    assert cheapest(plans) == [("good", 0, INF)]


def test_a_plan_between_two_others_may_never_win():
    plans = {"a": (0, 10), "b": (60, 5), "c": (100, 0)}
    assert [name for name, *_ in cheapest(plans)] == ["a", "c"]
    # A little cheaper, and it touches the point where the other two meet.
    plans["b"] = (50, 5)
    assert [name for name, *_ in cheapest(plans)] == ["a", "c"]
    plans["b"] = (40, 5)
    assert cheapest(plans) == [("a", 0, 8), ("b", 8, 12), ("c", 12, INF)]


def test_one_new_plan_can_throw_out_several():
    plans = {"a": (0, 10), "b": (30, 6), "c": (80, 3), "d": (31, 1)}
    names = [name for name, *_ in cheapest(plans)]
    assert names == ["a", "d"]


def test_the_regret_by_hand():
    plans = {"a": (0, 10), "b": (60, 5), "c": (100, 0)}
    # At 0 the regrets are 0, 60, 100. At 20 they are 100, 60, 0.
    assert least_regret(plans, 0, 20) == ("b", 60)
    assert least_regret(plans, 0, 4) == ("a", 0)
    assert least_regret(plans, 15, 15) == ("c", 0)


def test_equal_regrets_go_to_the_first():
    assert least_regret({"x": (10, 0), "y": (0, 1)}, 0, 20) == ("x", 10)
    assert least_regret({"y": (0, 1), "x": (10, 0)}, 0, 20) == ("y", 10)


def some_plans(rng, n):
    prices = rng.sample(range(1, 400), n)
    return {f"p{i}": (rng.randrange(2000), price / 4) for i, price in enumerate(prices)}


def test_random_plans_against_many_loads():
    rng = random.Random(7)
    for _ in range(80):
        plans = some_plans(rng, rng.randint(1, 12))
        result = cheapest(plans)
        assert result[0][1] == 0 and result[-1][2] == INF
        for (_, _, end), (_, start, _) in zip(result, result[1:]):
            assert end == start
        assert len({name for name, *_ in result}) == len(result)
        for name, start, end in result:
            assert start < end
            fixed, price = plans[name]
            for x in (
                start,
                min(end, start + 1e4),
                (start + min(end, start + 1e4)) / 2,
            ):
                least = min(f + p * x for f, p in plans.values())
                assert fixed + price * x == pytest.approx(least)


def test_random_ranges_against_many_loads():
    rng = random.Random(8)
    for _ in range(60):
        plans = some_plans(rng, 8)
        low, high = sorted(rng.sample(range(200), 2))
        loads = [low + (high - low) * i / 200 for i in range(201)]
        worst = {}
        for name, (fixed, price) in plans.items():
            worst[name] = max(
                fixed + price * x - min(f + p * x for f, p in plans.values())
                for x in loads
            )
        name, regret = least_regret(plans, low, high)
        assert regret == pytest.approx(min(worst.values()), abs=1e-6)
        assert worst[name] == pytest.approx(regret, abs=1e-6)


def test_a_hundred_thousand_plans():
    n = 100_000
    # Tangents of a parabola: each of them wins somewhere.
    plans = {i: (float(i * i), 2.0 * (n - i)) for i in range(n)}
    began = time.thread_time()
    assert len(cheapest(plans)) == n
    assert time.thread_time() - began < 0.8
