import re

import pytest
from _load import load_solution

parse_settings = load_solution(__file__).parse_settings


def fails_in_line(number, text):
    with pytest.raises(ValueError) as problem:
        parse_settings(text)
    assert re.match(rf"line {number}\b", str(problem.value)), (
        f"the message was: {problem.value}"
    )
    return problem.value


def test_names_and_numbers():
    assert parse_settings("rate = 0.1\nepochs = 20") == {"rate": 0.1, "epochs": 20.0}


def test_blanks_do_not_matter():
    assert parse_settings("  rate=1e-3 \n\tepochs   =   20") == {
        "rate": 0.001,
        "epochs": 20.0,
    }


def test_empty_lines_and_remarks_are_passed_over():
    assert parse_settings("\n# settings\nrate = 1 # high = 5\n   \n") == {"rate": 1.0}


def test_an_empty_text_has_no_settings():
    assert parse_settings("") == {}


def test_a_value_that_is_no_number():
    fails_in_line(2, "rate = 1\nepochs = many")
    fails_in_line(1, "rate =")


def test_a_line_without_an_equals_sign():
    fails_in_line(1, "rate 0.1")


def test_a_name_that_was_set_before():
    fails_in_line(3, "rate = 1\nepochs = 2\nrate = 1")


def test_empty_lines_count_for_the_number():
    fails_in_line(4, "\n# first\n\nrate = x")


def test_the_first_bad_line_is_named():
    fails_in_line(2, "a = 1\nb = x\nc = y")


def test_the_original_error_is_the_cause():
    problem = fails_in_line(1, "rate = fast")
    assert isinstance(problem.__cause__, ValueError) and "float" in str(
        problem.__cause__
    )
    assert fails_in_line(1, "rate 5").__cause__ is None
