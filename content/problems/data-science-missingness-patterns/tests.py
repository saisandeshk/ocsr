import warnings

import numpy as np

from _load import load_solution

gap_report = load_solution(__file__).gap_report
N = np.nan


def quietly(table, column):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return gap_report(table, column)


def test_a_small_table_by_hand():
    got = quietly(
        {"x": np.array([N, N, 1.0, 1.0]), "a": np.array([3.0, 5.0, 1.0, 3.0])}, "x"
    )
    # Means 4 and 2; the standard deviation of 3, 5, 1, 3 is the root of 2.
    assert (
        list(got) == ["a"]
        and np.isclose(got["a"], 2 / np.sqrt(2))
        and isinstance(got["a"], float)
    )


def test_the_sign_says_on_which_side_the_gaps_are():
    got = quietly(
        {
            "a": np.array([0.0, 0.0, 9.0]),
            "x": np.array([N, 1.0, 2.0]),
            "b": np.array([9.0, 0.0, 0.0]),
        },
        "x",
    )
    assert got["a"] < 0 < got["b"] and list(got) == ["a", "b"]


def test_gaps_in_the_other_columns_are_left_out():
    x = np.array([N, N, N, 1.0, 1.0, 1.0])
    a = np.array([4.0, N, 6.0, 1.0, 3.0, N])
    want = (5 - 2) / np.std([4.0, 6.0, 1.0, 3.0])
    assert np.isclose(quietly({"x": x, "a": a}, "x")["a"], want)


def test_a_column_without_scatter_says_nothing():
    assert quietly({"x": np.array([N, 1.0]), "a": np.array([7.0, 7.0])}, "x") == {
        "a": 0.0
    }


def test_a_side_without_any_number_says_nothing():
    got = quietly(
        {
            "x": np.array([N, N, 1.0, 1.0]),
            "a": np.array([N, N, 1.0, 3.0]),
            "b": np.full(4, N),
        },
        "x",
    )
    assert got == {"a": 0.0, "b": 0.0}


def test_no_gaps_or_nothing_else_give_an_empty_report():
    a = np.array([1.0, 2.0])
    assert quietly({"x": np.array([1.0, 2.0]), "a": a}, "x") == {}
    assert quietly({"x": np.array([N, N]), "a": a}, "x") == {}


def test_accidents_and_reasons_look_different():
    rng = np.random.default_rng(0)
    age, luck = rng.normal(40, 10, 8000), rng.random(8000)
    by_chance = np.where(luck < 0.2, N, 1.0)
    by_age = np.where(luck < 0.2 * (age > 45), N, 1.0)
    assert abs(quietly({"age": age, "x": by_chance}, "x")["age"]) < 0.1
    assert quietly({"age": age, "x": by_age}, "x")["age"] > 0.8


def test_the_table_is_not_changed():
    table = {"x": np.array([N, 1.0]), "a": np.array([N, 3.0])}
    gap_report(table, "x")
    assert (
        list(table) == ["x", "a"]
        and np.isnan(table["x"][0])
        and np.isnan(table["a"][0])
    )
