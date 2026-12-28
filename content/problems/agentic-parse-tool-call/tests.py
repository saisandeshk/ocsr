import json
import time

import pytest

from _load import load_solution

parse = load_solution(__file__).parse_tool_call


def test_the_call_alone():
    assert parse('{"name": "add", "arguments": {"a": 1, "b": [2, 3]}}') == (
        "add",
        {"a": 1, "b": [2, 3]},
    )


def test_words_and_fences_around_the_call():
    text = 'Sure!\n```json\n{"arguments": {}, "name": "ping", "id": 7}\n```\nDone.'
    assert parse(text) == ("ping", {})


def test_braces_and_quotes_inside_of_texts():
    args = {"code": 'if (x) { print("}{") }', "path": "C:\\new"}
    assert parse("call: " + json.dumps({"name": "run", "arguments": args}) + " }}") == (
        "run",
        args,
    )


def test_arguments_that_are_packed_into_a_text():
    text = json.dumps({"name": "weather", "arguments": json.dumps({"city": "Rome"})})
    assert parse(text) == ("weather", {"city": "Rome"})


def test_other_objects_before_the_call_are_skipped():
    text = 'State: {"step": 3}, {broken}, {"name": "x"}, {"name": 5, "arguments": {}} {"name": "go", "arguments": {}}'
    assert parse(text) == ("go", {})


def test_a_call_inside_of_another_object():
    text = '{"calls": [{"name": "first", "arguments": {"n": 1}}, {"name": "second", "arguments": {}}]}'
    assert parse(text) == ("first", {"n": 1})


def test_what_is_no_call_is_refused():
    for text in (
        "",
        "I cannot do that.",
        '{"name": "x"}',
        '{"name": "x", "arguments": [1]}',
        '{"name": "x", "arguments": "not json"}',
        '{"name": "x", "arguments": "[1, 2]"}',
        '{"name": "x", "arguments": {"a": 1}',
    ):
        with pytest.raises(ValueError):
            parse(text)


def test_a_long_reply_without_a_call_ends_soon():
    began = time.thread_time()
    with pytest.raises(ValueError):
        parse("words and { braces } " * 20_000)
    assert time.thread_time() - began < 2
