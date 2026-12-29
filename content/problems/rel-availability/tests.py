import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
availability, importance = mod.availability, mod.importance


def test_all_parts_are_needed():
    parts = {"a": 0.9, "b": 0.8, "c": 0.5}
    assert availability(parts, lambda up: len(up) == 3) == pytest.approx(0.36)


def test_one_of_several_is_enough():
    parts = {"a": 0.9, "b": 0.8, "c": 0.5}
    assert availability(parts, lambda up: bool(up)) == pytest.approx(
        1 - 0.1 * 0.2 * 0.5
    )


def test_two_of_three_are_needed():
    parts = dict.fromkeys("abc", 0.9)
    want = 0.9**3 + 3 * 0.9**2 * 0.1
    assert availability(parts, lambda up: len(up) >= 2) == pytest.approx(want)


def test_a_part_that_both_halves_use():
    def works(up):
        return {"x", "s"} <= up or {"y", "s"} <= up

    parts = {"x": 0.9, "y": 0.8, "s": 0.7}
    assert availability(parts, works) == pytest.approx(0.7 * 0.98)
    gain = importance(parts, works)
    assert list(gain) == ["x", "y", "s"]
    assert gain == pytest.approx({"x": 0.7 * 0.02, "y": 0.7 * 0.02, "s": 0.3 * 0.98})


def test_a_part_that_nobody_needs():
    parts = {"a": 0.6, "extra": 0.1}
    assert availability(parts, lambda up: "a" in up) == pytest.approx(0.6)
    assert importance(parts, lambda up: "a" in up) == pytest.approx(
        {"a": 0.4, "extra": 0}
    )


def test_parts_that_are_certain():
    parts = {"a": 1, "b": 0, "c": 0.5}
    assert availability(parts, lambda up: up >= {"a", "c"}) == pytest.approx(0.5)
    assert importance(parts, lambda up: up >= {"a", "b", "c"}) == pytest.approx(
        {"a": 0, "b": 0.5, "c": 0}
    )
    assert (
        availability({}, lambda up: True) == 1 and importance({}, lambda up: True) == {}
    )
    assert parts == {"a": 1, "b": 0, "c": 0.5}


def test_a_part_that_does_harm():
    # The system works if exactly one of the two is there.
    parts = {"a": 0.5, "b": 0.75}
    assert availability(parts, lambda up: len(up) == 1) == pytest.approx(0.5)
    gain = importance(parts, lambda up: len(up) == 1)
    assert gain == pytest.approx({"a": -0.25, "b": 0})


def test_against_ten_thousand_days():
    rng = random.Random(5)
    for _ in range(4):
        names = "abcdefg"
        parts = {n: rng.uniform(0.3, 0.95) for n in names}
        groups = [frozenset(rng.sample(names, rng.randint(1, 4))) for _ in range(3)]

        def works(up):
            return any(g <= up for g in groups)

        days = 20_000
        good = sum(
            works({n for n, p in parts.items() if rng.random() < p})
            for _ in range(days)
        )
        assert availability(parts, works) == pytest.approx(good / days, abs=0.017)
