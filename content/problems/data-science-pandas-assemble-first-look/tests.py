import pandas as pd

from _load import load_solution

suspicions = load_solution(__file__).suspicions


def of(values):
    return suspicions(pd.DataFrame({"x": values})).get("x", [])


def test_a_clean_table_has_none():
    assert suspicions(pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "x"]})) == {}


def test_one_value_only():
    assert (
        of([5, 5, 5]) == ["constant"]
        and of(["a", None, "a"]) == ["constant"]
        and of([5, 5, 6]) == []
    )


def test_an_empty_column_is_constant_and_nothing_else():
    assert of([None, None]) == ["constant"] and of([float("nan")] * 3) == ["constant"]


def test_numbers_that_are_texts():
    assert of(["1", "2.5", " 3 ", "-1,200", None]) == ["numbers as text"]
    # One word among them, and it may be right that they are texts.
    assert of(["1", "2", "none"]) == [] and of([1.0, 2.5]) == []


def test_the_same_word_in_two_spellings():
    assert of(["Oslo", "oslo", "Rome"]) == ["spellings"] and of(
        ["Oslo", "Oslo ", "Rome"]
    ) == ["spellings"]
    assert of(["Oslo", "Oslo", "Rome"]) == []


def test_a_code_has_to_come_up_twice():
    assert (
        of([20, -1, 30, -1]) == ["a number for missing"] and of([20, -1, 30, 31]) == []
    )
    assert of([999.0, 3.5, None, 999.0]) == ["a number for missing"]
    # Two different codes, each of them once.
    assert of([-1, -99, 5, 6]) == []


def test_several_findings_keep_their_order():
    assert of([-1, -1, None]) == ["constant", "a number for missing"]
    assert of(["7", "7"]) == ["constant", "numbers as text"]
    assert of(["1e3", "1E3", "2"]) == ["numbers as text", "spellings"]


def test_columns_keep_their_order():
    df = pd.DataFrame({"z": [1, 1], "fine": [1, 2], "a": ["1", "2"]})
    assert list(suspicions(df).items()) == [
        ("z", ["constant"]),
        ("a", ["numbers as text"]),
    ]
