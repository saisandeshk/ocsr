import pandas as pd

from _load import load_solution

arranged = load_solution(__file__).arranged


def names(df, keys):
    return arranged(df, keys).index.tolist()


def test_up_and_down_with_one_key():
    df = pd.DataFrame({"x": [3, 1, 2]}, index=["c", "a", "b"])
    assert names(df, [("x", "up")]) == ["a", "b", "c"] and names(
        df, [("x", "down")]
    ) == ["c", "b", "a"]


def test_words_follow_the_list():
    df = pd.DataFrame({"size": ["XL", "S", "L", "M", "S"]})
    assert arranged(df, [("size", ["S", "M", "L", "XL"])])["size"].tolist() == [
        "S",
        "S",
        "M",
        "L",
        "XL",
    ]


def test_the_second_key_decides_among_equals():
    df = pd.DataFrame({"a": ["y", "x", "y", "x"], "b": [1, 2, 3, 4]})
    assert names(df, [("a", "up"), ("b", "down")]) == [3, 1, 2, 0]
    assert names(df, [("b", "down"), ("a", "up")]) == [3, 2, 1, 0]


def test_equal_rows_keep_their_order_in_both_directions():
    df = pd.DataFrame({"x": [i % 3 for i in range(3000)]})
    up, down = names(df, [("x", "up")]), names(df, [("x", "down")])
    assert up == sorted(range(3000), key=lambda i: i % 3) and down == sorted(
        range(3000), key=lambda i: -(i % 3)
    )


def test_missing_values_come_last_both_ways():
    df = pd.DataFrame({"x": [None, 1.0, None, 2.0]})
    assert names(df, [("x", "up")]) == [1, 3, 0, 2] and names(df, [("x", "down")]) == [
        3,
        1,
        0,
        2,
    ]


def test_unknown_words_count_as_missing():
    df = pd.DataFrame({"m": ["Mai", None, "Feb", "Jan", "June"], "n": [1, 2, 3, 4, 0]})
    assert names(df, [("m", ["Jan", "Feb"])]) == [3, 2, 0, 1, 4]
    assert names(df, [("m", ["Jan", "Feb"]), ("n", "up")]) == [3, 2, 4, 0, 1]


def test_names_that_occur_twice_do_not_multiply_rows():
    df = pd.DataFrame({"x": [2, 1, 3]}, index=[7, 7, 7])
    got = arranged(df, [("x", "up")])
    assert got["x"].tolist() == [1, 2, 3] and got.index.tolist() == [7, 7, 7]


def test_the_table_is_not_changed():
    df = pd.DataFrame({"x": [3, 1, 2]})
    got = arranged(df, [("x", "up")])
    got.loc[0, "x"] = 99
    assert df["x"].tolist() == [3, 1, 2] and arranged(df, []).equals(df)
