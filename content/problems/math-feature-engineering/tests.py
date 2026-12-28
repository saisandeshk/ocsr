import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
on_circle, explained = mod.on_circle, mod.explained


def test_quarters_of_a_day():
    got = on_circle(np.array([0.0, 6.0, 12.0, 18.0]), 24)
    assert got == pytest.approx(np.array([[1, 0], [0, 1], [-1, 0], [0, -1]]), abs=1e-12)


def test_after_a_period_it_begins_again():
    t = np.array([1.0, 3.5, 6.0])
    for shift in (7, -7, 70):
        assert on_circle(t + shift, 7) == pytest.approx(on_circle(t, 7), abs=1e-9)


def test_neighbors_across_midnight_are_neighbors():
    p = on_circle(np.arange(24.0), 24)
    d = np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1)
    assert d == pytest.approx(np.full(24, d[0])) and np.linalg.norm(
        p, axis=1
    ) == pytest.approx(np.ones(24))


def test_a_perfect_line_is_explained():
    x = np.arange(10.0)
    assert explained(x[:, None], 3 * x + 5) == pytest.approx(1)


def test_a_column_that_says_nothing_explains_nothing():
    x, y = np.array([-1.0, 0, 1, 0]), np.array([0.0, 1, 0, -1])
    assert explained(x[:, None], y) == pytest.approx(0) and explained(
        np.full((4, 1), 7.0), y
    ) == pytest.approx(0)


def test_it_agrees_with_the_squared_correlation():
    rng = np.random.default_rng(1)
    x = rng.normal(size=200)
    y = 2 * x + rng.normal(size=200) + 50
    assert explained(x[:, None], y) == pytest.approx(np.corrcoef(x, y)[0, 1] ** 2)


def test_columns_that_depend_on_each_other_do_no_harm():
    rng = np.random.default_rng(2)
    X, y = rng.normal(size=(60, 2)), rng.normal(size=60)
    more = np.column_stack([X, X[:, 0] + X[:, 1], np.ones(60)])
    assert explained(more, y) == pytest.approx(explained(X, y))


def test_a_wave_with_any_top_is_found():
    t = np.arange(48.0) / 2
    for top in (0, 5.5, 17):
        y = 10 + 4 * np.cos(2 * np.pi * (t - top) / 24)
        assert explained(on_circle(t, 24), y) == pytest.approx(1)
