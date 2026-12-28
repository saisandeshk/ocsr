import random

from _load import load_solution

sort_by = load_solution(__file__).sort_by


def table(names, **columns):
    return [
        {"id": n, **{k: v[i] for k, v in columns.items()}} for i, n in enumerate(names)
    ]


def ids(rows):
    return "".join(row["id"] for row in rows)


def test_one_column_up_and_down():
    rows = table("abc", x=[2, 3, 1])
    assert ids(sort_by(rows, "x")) == "cab" and ids(sort_by(rows, "-x")) == "bac"


def test_two_columns_in_two_directions():
    rows = table("abcd", x=[1, 2, 2, 1], y=["p", "p", "q", "q"])
    assert (
        ids(sort_by(rows, "-x", "y")) == "bcad"
        and ids(sort_by(rows, "x", "-y")) == "dacb"
    )


def test_texts_can_go_backward_too():
    rows = table("abc", x=["Ann", "Anna", "Bo"], y=[1, 1, 1])
    assert ids(sort_by(rows, "-x")) == "cba" and ids(sort_by(rows, "y", "-x")) == "cba"


def test_equal_rows_keep_their_order():
    rows = table("abcde", x=[1, 2, 1, 2, 1])
    assert ids(sort_by(rows, "x")) == "acebd" and ids(sort_by(rows, "-x")) == "bdace"


def test_empty_values_come_last_in_both_directions():
    rows = table("abcd", x=[None, 2, None, 5])
    assert ids(sort_by(rows, "x")) == "bdac" and ids(sort_by(rows, "-x")) == "dbac"


def test_empty_values_in_the_second_column():
    rows = table("abcd", x=[1, 1, 0, 0], y=[None, "k", "k", None])
    assert (
        ids(sort_by(rows, "x", "-y")) == "cdba"
        and ids(sort_by(rows, "-x", "y")) == "bacd"
    )


def test_three_columns_agree_with_one_key():
    rng = random.Random(0)
    rows = [
        {"id": i, "a": rng.randrange(4), "b": rng.randrange(4), "c": rng.randrange(4)}
        for i in range(200)
    ]
    want = sorted(rows, key=lambda r: (r["a"], -r["b"], r["c"], r["id"]))
    assert sort_by(rows, "a", "-b", "c") == want


def test_the_rows_that_came_in_stay():
    rows = table("ba", x=[2, 1])
    got = sort_by(rows, "x")
    assert ids(rows) == "ba" and got[0] is rows[1] and got is not rows


def test_no_column_and_no_rows():
    rows = table("cab", x=[1, 2, 3])
    got = sort_by(rows)
    assert got == rows and got is not rows and sort_by([], "x", "-y") == []
