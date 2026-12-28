import pytest
from _load import load_solution

pipeline = load_solution(__file__).pipeline


def test_the_steps_run_from_the_first_to_the_last():
    assert pipeline(lambda x: x + 1, lambda x: x * 10)(2) == 30


def test_functions_that_are_there_already():
    assert pipeline(str.strip, str.lower, len)("  ABC ") == 3


def test_a_single_step():
    assert pipeline(abs)(-4) == 4


def test_the_first_step_takes_what_it_likes():
    assert pipeline(max, float)(3, 7, 5) == 7.0
    assert pipeline(sorted, list)([2, 3, 1], reverse=True) == [3, 2, 1]


def test_without_a_step_nothing_happens():
    value = [1, 2]
    assert pipeline()(value) is value


def test_nothing_runs_before_it_is_called():
    calls = []
    run = pipeline(
        lambda x: calls.append("first") or x, lambda x: calls.append("second") or x
    )
    assert calls == []
    run(1)
    assert calls == ["first", "second"]


def test_it_can_be_called_again():
    double_and_one = pipeline(lambda x: 2 * x, lambda x: x + 1)
    assert [double_and_one(x) for x in (1, 2, 3)] == [3, 5, 7]


def test_a_step_that_returns_nothing_passes_nothing_on():
    seen = []
    pipeline(lambda x: None, seen.append)(5)
    assert seen == [None]


def test_a_pipeline_in_a_pipeline():
    inner = pipeline(lambda x: x + 1, lambda x: x + 1)
    assert pipeline(inner, inner, str)(0) == "4"


def test_two_pipelines_do_not_share_their_steps():
    a, b = pipeline(lambda x: x + 1), pipeline(lambda x: x - 1)
    assert (a(0), b(0)) == (1, -1)


def test_an_error_in_a_step_comes_out():
    with pytest.raises(ZeroDivisionError):
        pipeline(lambda x: x - 1, lambda x: 1 / x)(1)
