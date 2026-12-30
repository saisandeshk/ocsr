import pytest

from _load import load_solution

Shadow = load_solution(__file__).Shadow


def twice(request):
    return 2.0 * request["x"]


def broken(request):
    raise ZeroDivisionError("oh")


def test_the_caller_gets_the_answer_of_the_live_model():
    shadow = Shadow(twice, lambda r: -1.0)
    assert [shadow({"x": k}) for k in range(3)] == [0, 2, 4]


def test_both_answers_are_written_down():
    shadow = Shadow(twice, lambda r: r["x"] + 1)
    shadow({"x": 5})
    assert shadow.log == [
        {"request": {"x": 5}, "live": 10.0, "candidate": 6, "error": None}
    ]


def test_a_candidate_that_breaks_hurts_nobody():
    shadow = Shadow(twice, broken)
    assert shadow({"x": 5}) == 10
    assert (
        shadow.log[0]["candidate"] is None
        and shadow.log[0]["error"] == "ZeroDivisionError"
    )


def test_a_candidate_that_changes_the_request_is_not_noticed():
    def greedy(request):
        request["x"] = 0
        request["tags"].clear()
        return 0.0

    shadow, request = Shadow(twice, greedy), {"x": 5, "tags": ["a", "b"]}
    assert shadow(request) == 10 and shadow(request) == 10
    assert (
        request
        == {"x": 5, "tags": ["a", "b"]}
        == shadow.log[0]["request"]
        == shadow.log[1]["request"]
    )


def test_the_log_keeps_the_request_as_it_was():
    shadow, request = Shadow(twice, twice), {"x": 1, "tags": []}
    shadow(request)
    request["x"] = 99
    request["tags"].append("later")
    assert shadow.log[0]["request"] == {"x": 1, "tags": []}


def test_an_error_of_the_live_model_reaches_the_caller():
    asked = []
    shadow = Shadow(broken, lambda r: asked.append(r) or 1.0)
    with pytest.raises(ZeroDivisionError):
        shadow({"x": 1})
    assert shadow.log == [] and asked == []


def test_the_report_counts_agreement_without_the_errors():
    def candidate(request):
        return 2.0 * request["x"] + {0: 0.0, 1: 0.5, 2: 0.6, 3: broken}[request["x"]]

    shadow = Shadow(twice, candidate)
    for x in (0, 1, 2, 3):
        shadow({"x": x})
    assert shadow.report(0.5) == {"requests": 4, "errors": 1, "agree": 2 / 3}
    assert shadow.report(0.1)["agree"] == 1 / 3


def test_a_report_without_any_answer_has_no_share():
    shadow = Shadow(twice, broken)
    assert shadow.report(1) == {"requests": 0, "errors": 0, "agree": None}
    shadow({"x": 1})
    assert shadow.report(1) == {"requests": 1, "errors": 1, "agree": None}
