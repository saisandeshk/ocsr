import time

import pytest

from _load import load_solution

calculate = load_solution(__file__).calculate


def refused(text):
    with pytest.raises(ValueError) as e:
        calculate(text)
    return str(e.value)


def test_sums_give_what_python_gives():
    for text in (
        "1 + 2 * 3",
        "(1 + 2) * 3",
        "7 // 2 - 7 % 4",
        "2 ** 3 ** 2",
        "-2 ** 2",
        "+3 - -4",
        "1.5e3 / 4",
        " 8 ",
    ):
        got = calculate(text)
        assert got == eval(text) and type(got) is type(eval(text))


def test_names_and_calls_are_refused():
    assert (
        refused("x + 1") == "not allowed: Name"
        and refused("abs(-1)") == "not allowed: Call"
    )
    assert (
        refused("(1).real") == "not allowed: Attribute"
        and refused("[1][0]") == "not allowed: Subscript"
    )


def test_nothing_is_run_before_it_is_refused(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert refused("1 + open('made', 'w').write('x')") == "not allowed: Call"
    assert not (tmp_path / "made").exists()


def test_other_constants_are_no_numbers():
    assert (
        refused("True + 1")
        == refused("'a' * 3")
        == refused("2j * 2")
        == "not allowed: Constant"
    )


def test_other_operators_are_named():
    assert (
        refused("1 << 2") == "not allowed: LShift"
        and refused("~5") == "not allowed: Invert"
    )
    assert (
        refused("1 < 2") == "not allowed: Compare"
        and refused("not 1") == "not allowed: Not"
    )


def test_the_first_problem_from_the_left_is_reported():
    assert (
        refused("a + 1 / 0") == "not allowed: Name"
        and refused("1 / 0 + a") == "division by zero"
    )


def test_huge_powers_are_refused_at_once():
    start = time.thread_time()
    assert (
        refused("9 ** 9 ** 9")
        == refused("10 ** 1001")
        == refused("(-7) ** 99999999")
        == "too large"
    )
    assert time.thread_time() - start < 1


def test_powers_that_stay_small_are_fine():
    assert calculate("10 ** 1000") == 10**1000 and calculate("1 ** 99999999999") == 1
    assert (
        calculate("(-1) ** 10000001") == -1
        and calculate("0 ** 99999999999") == 0
        and calculate("2 ** -3") == 0.125
    )


def test_division_by_zero_in_all_its_forms():
    for text in ("1 / 0", "1 // (2 - 2)", "5 % 0.0", "0 ** -1", "(3 - 3.0) ** -2"):
        assert refused(text) == "division by zero"


def test_results_that_are_no_real_numbers():
    assert (
        refused("(-8) ** 0.5") == "not a real number" and calculate("(-8) ** 3") == -512
    )


def test_decimal_numbers_that_grow_too_large():
    assert refused("9.9 ** 400") == refused("10 ** 400 * 1.5") == "too large"


def test_a_text_that_cannot_be_read():
    for text in ("2 +", "", "1 2", "x = 3", "import os"):
        assert refused(text) == "not an expression"
