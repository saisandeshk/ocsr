import math
import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
errors, progress, explore = mod.errors, mod.progress, mod.explore


def test_the_error_is_measured_before_the_guess_moves():
    # The guess is 0, then 1, then 1.5.
    assert errors(np.full((3, 2), 2.0), 0.5) == pytest.approx([4, 1, 0.25])


def test_the_error_is_a_mean_over_the_numbers():
    assert (
        errors(np.array([[3.0, 0.0, 0.0]]), 0.1) == pytest.approx([3])
        and len(errors(np.empty((0, 4)), 0.1)) == 0
    )


def test_noise_never_gets_boring():
    e = errors(np.random.default_rng(1).normal(size=(400, 50)), 0.05)
    assert e[-100:].mean() == pytest.approx(1, abs=0.1) and e.mean() > 0.9


def test_progress_compares_two_groups():
    assert progress([9, 5, 3, 2, 1, 0], 2) == pytest.approx(2.5 - 0.5) and progress(
        [9, 9, 1, 1, 5, 5], 2
    ) == pytest.approx(-4)
    assert (
        progress(np.array([4.0, 1.0]), 1) == 3
        and progress([1, 2, 3], 2) == math.inf
        and progress([], 1) == math.inf
    )


def test_surprise_goes_where_it_was_wrong_the_most():
    calls = []

    def place(name, values):
        return lambda t: calls.append((name, t)) or np.array([values[t]])

    # With the rate 1 the guess is what was seen last.
    places = {"a": place("a", [3, 3, 9]), "b": place("b", [2, 5, 5, 5])}
    assert explore(places, 5, 1.0, 1, "surprise") == {"a": 2, "b": 3}
    # Errors: a 9, b 4, then a 0, b 9, b 0.
    assert calls == [("a", 0), ("b", 0), ("a", 1), ("b", 1), ("b", 2)]


def test_a_place_with_more_numbers_is_not_more_surprising():
    # The errors are 9, and the mean of four times 4.
    places = {"a": lambda t: np.full(1, -3.0), "b": lambda t: np.full(4, 2.0)}
    assert explore(places, 3, 1.0, 1, "surprise") == {"a": 2, "b": 1}


def test_progress_gives_each_place_a_chance_first():
    places = {n: (lambda t: np.zeros(2)) for n in "abc"}
    assert explore(places, 6, 0.5, 1, "progress") == {"a": 2, "b": 2, "c": 2}
    # After that, all rewards are 0, and the first one is taken.
    assert explore(places, 10, 0.5, 1, "progress") == {"a": 6, "b": 2, "c": 2}


def test_one_agent_watches_television_and_the_other_reads():
    counts = {}
    for by in ("surprise", "progress"):
        rng = np.random.default_rng(3)
        places = {
            "tv": lambda t: rng.normal(size=30),
            "book": lambda t: np.linspace(-3, 3, 30),
        }
        counts[by] = explore(places, 150, 0.04, 6, by)
    assert counts["surprise"]["tv"] > 100 and counts["progress"]["book"] > 100
    assert all(sum(c.values()) == 150 for c in counts.values())


def test_many_visits_are_quick():
    rng = np.random.default_rng(4)
    start = time.thread_time()
    explore(
        {"a": lambda t: rng.normal(size=10), "b": lambda t: rng.normal(size=10)},
        400,
        0.1,
        5,
        "progress",
    )
    assert time.thread_time() - start < 2
