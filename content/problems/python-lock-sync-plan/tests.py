import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
plan, apply = mod.plan, mod.apply


def test_a_missing_package_is_installed():
    assert plan({"a": "1"}, {}) == [("a", None, "1")]


def test_another_version_is_replaced_in_either_direction():
    assert plan({"a": "2"}, {"a": "1"}) == [("a", "1", "2")]
    assert plan({"a": "1"}, {"a": "2"}) == [("a", "2", "1")]


def test_a_package_too_many_is_removed():
    assert plan({}, {"a": "1"}) == [("a", "1", None)]


def test_what_is_right_already_needs_no_step():
    assert plan({"a": "1", "b": "2"}, {"b": "2", "a": "1"}) == []


def test_the_steps_are_sorted_by_package():
    got = plan({"m": "1", "a": "1", "z": "2"}, {"z": "1", "k": "1"})
    assert [step[0] for step in got] == ["a", "k", "m", "z"]


def test_the_steps_lead_to_the_goal_from_every_state():
    rng = random.Random(0)
    some = lambda: {p: str(rng.randint(1, 3)) for p in "abcdef" if rng.random() < 0.6}
    for _ in range(200):
        should, now = some(), some()
        after = apply(plan(should, now), now)
        assert after == should and plan(should, after) == []


def test_a_removed_package_is_gone():
    assert apply([("a", "1", None)], {"a": "1", "b": "2"}) == {"b": "2"}


def test_a_plan_for_another_state_is_refused():
    for now in ({"a": "3"}, {}):
        with pytest.raises(ValueError):
            apply([("a", "1", "2")], now)
    with pytest.raises(ValueError):
        apply([("a", None, "2")], {"a": "1"})


def test_the_old_state_stays_as_it_was():
    now = {"a": "1", "b": "1"}
    apply([("a", "1", "2")], now)
    with pytest.raises(ValueError):
        apply([("a", "1", "2"), ("b", "9", "2")], now)
    assert now == {"a": "1", "b": "1"}
