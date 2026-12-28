import numpy as np
import pandas as pd
import pytest

from _load import load_solution

monthly = load_solution(__file__).monthly


def orders(*rows):
    return pd.DataFrame(rows, columns=["date", "amount"])


def test_two_months_one_after_the_other():
    t = monthly(
        orders(("2026-01-05", 40.0), ("2026-02-07", 30.0), ("2026-02-08", 20.0)),
        "2026-02-28",
    )
    assert t.index.tolist() == ["2026-01", "2026-02"] and t["orders"].tolist() == [1, 2]
    assert t["revenue"].tolist() == [40, 50] and t["growth"].tolist()[
        1
    ] == pytest.approx(0.25)


def test_a_month_without_orders_is_there():
    t = monthly(orders(("2026-05-05", 10.0), ("2026-07-05", 30.0)), "2026-07-31")
    assert t.index.tolist() == ["2026-05", "2026-06", "2026-07"]
    assert t["orders"].tolist() == [1, 0, 1] and t["revenue"].tolist() == [10, 0, 30]


def test_growth_after_nothing_has_no_meaning():
    t = monthly(orders(("2026-05-05", 10.0), ("2026-07-05", 30.0)), "2026-07-31")
    assert (
        np.isnan(t["growth"].iloc[0])
        and t["growth"].iloc[1] == -1
        and np.isnan(t["growth"].iloc[2])
    )


def test_a_month_that_is_not_over():
    rows = orders(("2026-05-05", 10.0), ("2026-06-05", 5.0))
    early, late = monthly(rows, "2026-06-29"), monthly(rows, "2026-06-30")
    assert early["complete"].tolist() == [True, False] and np.isnan(
        early["growth"].iloc[1]
    )
    assert late["complete"].tolist() == [True, True] and late["growth"].iloc[
        1
    ] == pytest.approx(-0.5)


def test_months_after_the_last_order_count():
    t = monthly(orders(("2026-11-30", 8.0)), "2027-02-10")
    assert t.index.tolist() == ["2026-11", "2026-12", "2027-01", "2027-02"]
    assert t["revenue"].tolist() == [8, 0, 0, 0] and t["complete"].tolist() == [
        True,
        True,
        True,
        False,
    ]


def test_the_order_of_the_rows_does_not_matter():
    rows = orders(
        ("2026-03-01", 6.0),
        ("2026-01-31", 2.0),
        ("2026-02-28", 3.0),
        ("2026-01-01", 1.0),
    )
    t = monthly(rows, "2026-03-31")
    assert t["revenue"].tolist() == [3, 3, 6] and t["growth"].tolist()[
        1:
    ] == pytest.approx([0, 1])


def test_a_leap_year_has_its_own_end():
    rows = orders(
        ("2028-02-01", 6.0),
    )
    assert monthly(rows, "2028-02-28")["complete"].tolist() == [False]
    assert monthly(rows, "2028-02-29")["complete"].tolist() == [True]


def test_the_columns_and_the_table_that_is_passed_in():
    rows = orders(("2026-01-05", 40.0))
    before = rows.copy()
    assert monthly(rows, "2026-01-31").columns.tolist() == [
        "orders",
        "revenue",
        "complete",
        "growth",
    ]
    assert rows.equals(before)
