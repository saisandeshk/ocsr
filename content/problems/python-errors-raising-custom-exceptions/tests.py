import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
ShapeError = _module.ShapeError
check_shape = _module.check_shape


def test_the_error_is_a_value_error_with_three_attributes():
    problem = ShapeError("mask", (None, 3), (4, 5))
    assert isinstance(problem, ValueError)
    assert (problem.name, problem.expected, problem.got) == ("mask", (None, 3), (4, 5))


def test_its_text_names_all_three():
    text = str(ShapeError("mask", (None, 3), (4, 5)))
    assert "mask" in text and "(None, 3)" in text and "(4, 5)" in text


def test_a_shape_that_fits():
    assert check_shape(np.zeros((2, 3)), (2, 3)) == {}
    assert check_shape(np.zeros((2, 3)), (None, 3)) == {}


def test_a_length_that_is_wrong():
    with pytest.raises(ShapeError) as problem:
        check_shape(np.zeros((2, 3)), (2, 4), name="weights")
    assert (problem.value.name, problem.value.expected, problem.value.got) == (
        "weights",
        (2, 4),
        (2, 3),
    )


def test_the_number_of_axes_counts():
    for expected in ((6,), (2, 3, 1), (None,), ()):
        with pytest.raises(ShapeError):
            check_shape(np.zeros((2, 3)), expected)


def test_a_text_stands_for_the_same_length():
    assert check_shape(np.zeros((8, 3, 32, 32)), ("batch", 3, "side", "side")) == {
        "batch": 8,
        "side": 32,
    }
    with pytest.raises(ShapeError):
        check_shape(np.zeros((8, 32, 30)), ("batch", "side", "side"))


def test_the_lengths_come_back():
    n, d = check_shape(np.zeros((5, 7)), ("n", "d")).values()
    assert (n, d) == (5, 7)


def test_an_axis_of_length_0():
    assert check_shape(np.zeros((0, 3)), ("n", 3)) == {"n": 0}
    with pytest.raises(ShapeError):
        check_shape(np.zeros((0, 3)), (1, 3))
    with pytest.raises(ShapeError):
        check_shape(np.zeros((0, 3)), ("n", "n"))


def test_a_single_number_has_no_axes():
    assert check_shape(np.array(5.0), ()) == {}


def test_who_catches_a_value_error_catches_it_too():
    try:
        check_shape(np.zeros(3), (4,))
    except ValueError as problem:
        assert problem.got == (3,)
