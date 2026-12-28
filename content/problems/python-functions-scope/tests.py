import pytest
from _load import load_solution

resolve = load_solution(__file__).resolve

MODULE, ALWAYS = {"x": 10, "rate": 0.1}, {"len": len, "print": print}


def test_the_innermost_name_wins():
    assert resolve("x", [{"x": 5}, {"x": 7}, MODULE, ALWAYS]) == 5
    assert resolve("x", [{}, {"x": 7}, MODULE, ALWAYS]) == 7


def test_the_search_goes_on_to_the_outside():
    assert resolve("rate", [{"x": 5}, {"y": 1}, MODULE, ALWAYS]) == 0.1
    assert resolve("len", [{}, MODULE, ALWAYS]) is len


def test_a_builtin_can_be_hidden():
    assert resolve("len", [{}, {"len": 3}, ALWAYS]) == 3


def test_a_name_that_is_nowhere():
    with pytest.raises(NameError) as problem:
        resolve("y", [{}, MODULE, ALWAYS])
    assert not isinstance(problem.value, UnboundLocalError)


def test_an_assignment_further_down_makes_the_name_local():
    with pytest.raises(UnboundLocalError):
        resolve("x", [{}, MODULE, ALWAYS], assigned={"x"})
    with pytest.raises(UnboundLocalError):
        resolve("y", [{}, MODULE, ALWAYS], assigned=["z", "y"])


def test_after_the_assignment_it_has_its_value():
    assert resolve("x", [{"x": 5}, MODULE, ALWAYS], assigned={"x"}) == 5


def test_other_names_do_not_care_what_is_assigned():
    assert resolve("rate", [{}, MODULE, ALWAYS], assigned={"x"}) == 0.1


def test_a_name_can_be_tied_to_nothing():
    for empty in (None, 0, "", []):
        assert resolve("x", [{"x": empty}, MODULE]) is empty


def test_in_a_module_there_is_no_function_around():
    assert resolve("x", [MODULE, ALWAYS]) == 10


def test_no_dict_is_changed():
    local, outer = {}, {"a": 1}
    resolve("a", [local, outer])
    assert local == {} and outer == {"a": 1}
