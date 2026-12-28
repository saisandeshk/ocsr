import numpy as np
import pandas as pd
import pytest

from _load import load_solution

daily = load_solution(__file__).daily


def series(start, periods, value=1.0):
    return pd.Series(
        value, index=pd.date_range(start, periods=periods, freq="h", tz="UTC")
    )


def days(table):
    return table.index.strftime("%Y-%m-%d").tolist()


def test_an_ordinary_day_has_24_hours():
    t = daily(series("2026-01-10", 48, 0.5), "UTC")
    assert days(t) == ["2026-01-10", "2026-01-11"]
    assert (
        t["total"].tolist() == [12, 12]
        and t["hours"].tolist() == [24, 24]
        and t["per hour"].tolist() == [0.5, 0.5]
    )


def test_the_days_are_cut_at_local_midnight():
    # In Kolkata it is five and a half hours later than in UTC.
    t = daily(series("2026-01-10 18:00", 3), "Asia/Kolkata")
    assert days(t) == ["2026-01-10", "2026-01-11"] and t["total"].tolist() == [1, 2]
    assert t.index[0] == pd.Timestamp("2026-01-10", tz="Asia/Kolkata")


def test_a_day_in_march_and_one_in_october():
    spring = daily(series("2026-03-28 23:00", 23), "Europe/Berlin")
    autumn = daily(series("2026-10-24 22:00", 25), "Europe/Berlin")
    assert spring["hours"].tolist() == [23] and spring["total"].tolist() == [23]
    assert autumn["hours"].tolist() == [25] and autumn["per hour"].tolist() == [1.0]


def test_other_zones_change_on_other_days():
    t = daily(series("2026-03-07 05:00", 95), "America/New_York")
    assert t["hours"].tolist() == [24, 23, 24, 24]


def test_a_day_without_readings_is_there():
    r = pd.concat(
        [series("2026-05-01 10:00", 2, 3.0), series("2026-05-03 10:00", 1, 4.0)]
    )
    t = daily(r, "UTC")
    assert t["total"].tolist() == [6, 0, 4] and t["per hour"].tolist() == pytest.approx(
        [0.25, 0, 4 / 24]
    )


def test_the_hours_belong_to_the_calendar():
    t = daily(series("2026-03-29 10:00", 2), "Europe/Berlin")
    assert t["hours"].tolist() == [23] and t["per hour"].tolist() == pytest.approx(
        [2 / 23]
    )


def test_the_order_of_the_readings_does_not_matter():
    r = series("2026-03-27 23:00", 95) * np.arange(95)
    a, b = (
        daily(r, "Europe/Berlin"),
        daily(r.sample(frac=1, random_state=1), "Europe/Berlin"),
    )
    assert (
        a.index.equals(b.index)
        and np.allclose(a, b)
        and a["total"].sum() == pytest.approx(r.sum())
    )


def test_the_columns_are_named_and_whole_numbers_are_whole():
    t = daily(series("2026-01-10", 3), "UTC")
    assert (
        t.columns.tolist() == ["total", "hours", "per hour"]
        and t["hours"].dtype.kind == "i"
    )
