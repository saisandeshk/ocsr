import pytest

from _load import load_solution

mod = load_solution(__file__)
records, columns = mod.records, mod.columns

HEADER = ["name", "age"]
ROWS = [["Ada", 36], ["Bo", 41], ["Cy", 29]]


def test_each_row_becomes_a_dictionary():
    assert records(HEADER, ROWS[:2]) == [
        {"name": "Ada", "age": 36},
        {"name": "Bo", "age": 41},
    ]


def test_each_column_becomes_a_list():
    assert columns(HEADER, ROWS) == {"name": ["Ada", "Bo", "Cy"], "age": [36, 41, 29]}


def test_a_short_row_is_named_and_not_cut():
    rows = ROWS + [["Dan"]] + ROWS
    for f in (records, columns):
        with pytest.raises(ValueError, match="4"):
            f(HEADER, rows)


def test_a_long_row_is_an_error_too():
    for f in (records, columns):
        with pytest.raises(ValueError, match="2"):
            f(["a", "b", "c"], [[7, 8, 9], [7, 8, 9, 9], [7, 8, 9]])


def test_an_empty_row_is_a_short_one():
    with pytest.raises(ValueError, match="1"):
        records(HEADER, [[]])


def test_all_rows_equally_short_are_an_error():
    with pytest.raises(ValueError):
        columns(["a", "b", "c"], [[7, 8], [7, 8]])


def test_no_rows_still_have_their_columns():
    assert records(HEADER, []) == [] and columns(HEADER, []) == {"name": [], "age": []}


def test_the_lists_that_came_in_stay():
    header, rows = ["a", "b"], [[1, 2], [3, 4]]
    got = columns(header, rows)
    got["a"].append(9)
    records(header, rows)[0]["a"] = 9
    assert header == ["a", "b"] and rows == [[1, 2], [3, 4]]
