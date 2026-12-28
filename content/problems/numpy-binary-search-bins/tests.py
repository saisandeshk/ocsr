import time

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
drawer, tax = mod.drawer, mod.tax

LIMITS, RATES = np.array([0.0, 100.0, 500.0, 501.0]), np.array([0.1, 0.5, 0.0, 1.0])


def slowly(x):
    total = 0.0
    for k, rate in enumerate(RATES):
        top = LIMITS[k + 1] if k + 1 < len(LIMITS) else np.inf
        total += rate * max(0.0, min(x, top) - LIMITS[k])
    return total


def test_each_value_finds_its_drawer():
    assert drawer(np.array([50, 499.9, 500.5, 1e9, 0.1]), LIMITS).tolist() == [0, 1, 2, 3, 0]


def test_a_value_on_a_limit_belongs_to_the_drawer_that_begins_there():
    assert drawer(LIMITS, LIMITS).tolist() == [0, 1, 2, 3]


def test_only_the_part_above_a_limit_has_the_higher_rate():
    got = tax(np.array([0.0, 100, 200, 500, 501, 511]), LIMITS, RATES)
    assert got == pytest.approx([0, 10, 60, 210, 210, 220])


def test_it_agrees_with_the_way_drawer_by_drawer():
    x = np.random.default_rng(1).uniform(0, 1000, 300)
    assert tax(x, LIMITS, RATES) == pytest.approx([slowly(v) for v in x])


def test_the_tax_has_no_jumps():
    for limit in LIMITS[1:]:
        a, b = tax(np.array([limit - 1e-7, limit]), LIMITS, RATES)
        assert b - a == pytest.approx(0, abs=1e-6)


def test_more_income_never_leaves_less():
    x = np.linspace(0, 2000, 5001)
    assert (np.diff(x - tax(x, LIMITS, RATES)) > -1e-9).all()


def test_one_rate_for_everything():
    x = np.array([0.0, 3.0, 80.0])
    assert tax(x, np.array([0.0]), np.array([0.25])) == pytest.approx(x / 4) and drawer(x, np.array([0.0])).tolist() == [0, 0, 0]


def test_a_million_people_are_quick():
    rng = np.random.default_rng(2)
    limits = np.append(0.0, np.sort(rng.uniform(0, 1e6, 49)))
    x = rng.uniform(0, 1.2e6, 1_000_000)
    start = time.perf_counter()
    tax(x, limits, rng.random(50))
    assert time.perf_counter() - start < 1
