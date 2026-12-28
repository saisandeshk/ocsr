import random

import pytest

from _load import load_solution

schedule = load_solution(__file__).schedule


def length(plan):
    """The longest chain, found by trying all of them."""

    def end(step):
        seconds, needs = plan[step]
        return seconds + max((end(x) for x in needs), default=0)

    return max(end(x) for x in plan)


def test_two_steps_side_by_side():
    assert schedule({"a": (5, []), "b": (2, [])}) == ({"a": (0, 0), "b": (0, 3)}, 5)


def test_a_chain_has_no_slack():
    assert schedule({"a": (1, []), "b": (2, ["a"]), "c": (3, ["b"])}) == (
        {"a": (0, 0), "b": (1, 0), "c": (3, 0)},
        6,
    )


def test_a_step_waits_for_the_last_one_that_it_needs():
    steps, total = schedule({"a": (1, []), "b": (7, []), "c": (2, ["a", "b"])})
    assert steps == {"a": (0, 6), "b": (0, 0), "c": (7, 0)} and total == 9


def test_the_plan_can_stand_in_any_order():
    steps, total = schedule(
        {"last": (1, ["mid"]), "mid": (1, ["first"]), "first": (1, [])}
    )
    assert (
        list(steps) == ["last", "mid", "first"]
        and steps["last"] == (2, 0)
        and total == 3
    )


def test_slack_is_shared_along_a_chain():
    plan = {"long": (10, []), "a": (2, []), "b": (3, ["a"]), "end": (1, ["long", "b"])}
    assert schedule(plan)[0] == {
        "long": (0, 0),
        "a": (0, 5),
        "b": (2, 5),
        "end": (10, 0),
    }


def test_circles_and_unknown_steps_are_errors():
    for plan in (
        {"a": (1, ["b"]), "b": (1, ["a"])},
        {"a": (1, ["a"])},
        {"a": (1, ["x"])},
    ):
        with pytest.raises(ValueError):
            schedule(plan)


def test_an_empty_plan_takes_no_time():
    assert schedule({}) == ({}, 0)


def test_slack_is_exactly_what_a_step_can_lose():
    rng = random.Random(0)
    for _ in range(60):
        names = [f"s{i}" for i in range(rng.randint(1, 9))]
        plan = {
            n: (rng.randint(1, 9), rng.sample(names[:i], rng.randint(0, min(i, 3))))
            for i, n in enumerate(names)
        }
        steps, total = schedule(plan)
        assert total == length(plan)
        for n, (_, slack) in steps.items():
            seconds, needs = plan[n]
            assert length({**plan, n: (seconds + slack, needs)}) == total
            assert length({**plan, n: (seconds + slack + 1, needs)}) == total + 1
