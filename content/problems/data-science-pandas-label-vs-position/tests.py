import pandas as pd

from _load import load_solution

mod = load_solution(__file__)
before, corrected = mod.before, mod.corrected


def small():
    return pd.DataFrame({"x": [10.0, 20.0, 30.0, 40.0, 50.0]}, index=[0, 1, 2, 3, 4])


def test_the_row_in_front_is_found():
    t = small()
    got = before(t, t[t["x"] > 35])
    assert got["x"].tolist() == [30.0, 40.0] and got.index.tolist() == [3, 4]


def test_the_first_row_has_nothing_in_front():
    t = small()
    got = before(t, t[t["x"].isin([10, 30])])
    assert pd.isna(got.loc[0, "x"]) and got.loc[2, "x"] == 20.0


def test_after_removing_rows_places_count():
    t = small().drop(index=[1, 3])
    assert before(t, t[t["x"] > 20])["x"].tolist() == [10.0, 30.0]


def test_after_sorting_places_count():
    t = small().sort_values("x", ascending=False)
    assert before(t, t[t["x"] < 25])["x"].tolist() == [30.0, 20.0]


def test_names_can_be_texts():
    t = pd.DataFrame({"x": [1.0, 2.0, 3.0]}, index=["b", "c", "a"])
    got = before(t, t.loc[["a", "c"]])
    assert got.index.tolist() == ["a", "c"] and got["x"].tolist() == [2.0, 1.0]


def test_all_columns_come_along():
    t = pd.DataFrame({"x": [1.0, 2.0], "word": ["one", "two"]})
    got = before(t, t.iloc[[1]])
    assert got.columns.tolist() == ["x", "word"] and got.iloc[0].tolist() == [
        1.0,
        "one",
    ]


def test_only_the_found_rows_are_corrected():
    t = small().drop(index=[0])
    got = corrected(t, t[t["x"] > 35], "x", 0.0)
    assert got["x"].tolist() == [20.0, 30.0, 0.0, 0.0] and got.index.tolist() == [
        1,
        2,
        3,
        4,
    ]


def test_the_order_of_what_was_found_does_not_matter():
    t = small()
    assert corrected(t, t.loc[[4, 0]], "x", -1.0)["x"].tolist() == [
        -1.0,
        20.0,
        30.0,
        40.0,
        -1.0,
    ]


def test_nothing_that_is_passed_in_changes():
    t = small()
    found = t[t["x"] > 35]
    corrected(t, found, "x", 0.0)
    before(t, found)
    assert t.equals(small()) and found["x"].tolist() == [40.0, 50.0]


def test_nothing_was_found():
    t = small()
    none = t[t["x"] > 99]
    assert len(before(t, none)) == 0 and corrected(t, none, "x", 0.0).equals(t)
