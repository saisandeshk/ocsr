import numpy as np
import pandas as pd
import pytest

from _load import load_solution

mod = load_solution(__file__)
rates, adjusted = mod.rates, mod.adjusted


def cases(*cells):
    """(group, kind, hits, rows) as a table with one line for each row."""
    rows = [(g, k, int(i < hits)) for g, k, hits, n in cells for i in range(n)]
    return pd.DataFrame(rows, columns=["g", "k", "hit"])


STONES = (
    ("small", "A", 81, 87),
    ("large", "A", 192, 263),
    ("small", "B", 234, 270),
    ("large", "B", 55, 80),
)


def test_each_cell_has_its_own_rate():
    t = rates(
        cases(("x", "p", 1, 4), ("y", "p", 3, 4), ("x", "q", 1, 2), ("y", "q", 0, 5)),
        "g",
        "k",
        "hit",
    )
    assert t.loc["x"].tolist() == [0.25, 0.5] and t.loc["y"].tolist() == [0.75, 0.0]


def test_rows_and_columns_are_sorted_and_all_is_last():
    t = rates(
        cases(("b", "q", 1, 1), ("a", "p", 0, 1), ("c", "p", 1, 1)), "g", "k", "hit"
    )
    assert t.index.tolist() == ["a", "b", "c", "all"] and t.columns.tolist() == [
        "p",
        "q",
    ]


def test_the_last_row_counts_rows_and_not_cells():
    t = rates(cases(("x", "p", 9, 9), ("y", "p", 0, 1)), "g", "k", "hit")
    assert t.loc["all", "p"] == pytest.approx(0.9)


def test_an_empty_cell_is_missing():
    t = rates(cases(("x", "p", 1, 2), ("y", "q", 1, 1)), "g", "k", "hit")
    assert (
        np.isnan(t.loc["x", "q"])
        and np.isnan(t.loc["y", "p"])
        and t.loc["all"].tolist() == [0.5, 1.0]
    )


def test_the_stones_turn_around():
    df = cases(*STONES)
    t, a = rates(df, "g", "k", "hit"), adjusted(df, "g", "k", "hit")
    assert (t["A"] > t["B"]).tolist() == [True, True, False]
    # 357 of 700 had small stones.
    assert (
        a["A"] == pytest.approx(357 / 700 * 81 / 87 + 343 / 700 * 192 / 263)
        and a["A"] > a["B"]
    )


def test_with_the_same_mixture_nothing_changes():
    df = cases(("x", "p", 1, 4), ("y", "p", 6, 8), ("x", "q", 1, 2), ("y", "q", 3, 4))
    a, t = adjusted(df, "g", "k", "hit"), rates(df, "g", "k", "hit")
    assert a.tolist() == pytest.approx(t.loc["all"].tolist())


def test_the_adjusted_rate_uses_the_shares_of_everybody():
    # Groups of 2, 4 and 10 rows.
    df = cases(
        ("a", "p", 1, 1),
        ("a", "q", 0, 1),
        ("b", "p", 1, 2),
        ("b", "q", 2, 2),
        ("c", "p", 0, 9),
        ("c", "q", 1, 1),
    )
    a = adjusted(df, "g", "k", "hit")
    assert a.index.tolist() == ["p", "q"] and a.tolist() == pytest.approx(
        [(2 + 4 * 0.5) / 16, (4 + 10) / 16]
    )


def test_the_table_is_not_changed():
    df = cases(*STONES)
    before = df.copy()
    rates(df, "g", "k", "hit")
    adjusted(df, "g", "k", "hit")
    assert df.equals(before)
