import copy

import pytest

from _load import load_solution

tool_call_metrics = load_solution(__file__).tool_call_metrics


def _check(predicted, expected, precision, recall, f1, name_f1):
    got = tool_call_metrics(predicted, expected)
    assert got == pytest.approx(
        {"precision": precision, "recall": recall, "f1": f1, "name_f1": name_f1}
    )


def test_the_right_calls_in_another_order():
    calls = [("a", {"x": 1}), ("b", {}), ("c", {"y": "z"})]
    _check(calls[::-1], calls, 1, 1, 1, 1)


def test_one_call_too_many():
    _check([("a", {}), ("b", {})], [("a", {})], 1 / 2, 1, 2 / 3, 2 / 3)


def test_one_call_missing():
    _check([("a", {})], [("a", {}), ("b", {}), ("c", {})], 1, 1 / 3, 1 / 2, 1 / 2)


def test_the_right_tools_with_wrong_arguments():
    _check(
        [("a", {"x": 1}), ("b", {"x": 1})],
        [("a", {"x": 2}), ("b", {"x": 1})],
        1 / 2,
        1 / 2,
        1 / 2,
        1,
    )


def test_the_same_arguments_for_another_tool():
    _check([("a", {"x": 1})], [("b", {"x": 1})], 0, 0, 0, 0)


def test_a_repeated_call_matches_once():
    # 1 of 3 made, 1 of 1 expected: F1 = 2/4.
    _check([("a", {"x": 1})] * 3, [("a", {"x": 1})], 1 / 3, 1, 1 / 2, 1 / 2)


def test_a_call_that_is_expected_twice():
    _check([("a", {})], [("a", {})] * 2, 1, 1 / 2, 2 / 3, 2 / 3)
    _check([("a", {})] * 2, [("a", {})] * 2, 1, 1, 1, 1)


def test_the_order_of_keys_does_not_matter_at_any_depth():
    one = [("a", {"x": 1, "more": {"k": [1, {"p": 1, "q": 2}], "l": None}})]
    two = [("a", {"more": {"l": None, "k": [1, {"q": 2, "p": 1}]}, "x": 1})]
    _check(one, two, 1, 1, 1, 1)


def test_the_order_in_a_list_does_matter():
    _check([("a", {"x": [1, 2]})], [("a", {"x": [2, 1]})], 0, 0, 0, 1)


def test_a_number_is_not_its_text():
    _check([("a", {"x": "1"})], [("a", {"x": 1})], 0, 0, 0, 1)


def test_holding_still_can_be_right():
    _check([], [], 1, 1, 1, 1)


def test_one_empty_list():
    _check([("a", {})], [], 0, 0, 0, 0)
    _check([], [("a", {})], 0, 0, 0, 0)


def test_the_calls_stay_as_they_were():
    made, expected = [("a", {"y": [2, 1], "x": 1})], [("a", {"x": 1, "y": [2, 1]})]
    keep = copy.deepcopy((made, expected))
    tool_call_metrics(made, expected)
    assert (made, expected) == keep and list(made[0][1]) == ["y", "x"]
