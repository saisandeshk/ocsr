import inspect
import itertools

import pytest
from _load import load_solution

bind = load_solution(__file__).bind

NAMES, DEFAULTS = ["data", "rate", "epochs", "seed"], {"epochs": 1, "seed": None}


def test_by_position_from_the_left():
    assert bind(["a", "b"], {}, (1, 2), {}) == {"a": 1, "b": 2}


def test_by_name_in_any_order():
    got = bind(["a", "b", "c"], {}, (), {"c": 3, "a": 1, "b": 2})
    assert list(got.items()) == [("a", 1), ("b", 2), ("c", 3)]


def test_what_is_empty_takes_its_default():
    assert bind(NAMES, DEFAULTS, ("d", 0.1), {}) == {
        "data": "d",
        "rate": 0.1,
        "epochs": 1,
        "seed": None,
    }


def test_a_value_goes_before_a_default():
    assert bind(NAMES, DEFAULTS, ("d", 0.1, 7), {"seed": 3})["epochs"] == 7
    assert bind(NAMES, DEFAULTS, ("d", 0.1), {"epochs": None})["epochs"] is None


def test_a_parameter_gets_two_values():
    with pytest.raises(TypeError):
        bind(NAMES, DEFAULTS, ("d", 0.1), {"rate": 0.2})


def test_too_many_values_by_position():
    with pytest.raises(TypeError):
        bind(["a"], {}, (1, 2), {})


def test_a_name_that_no_parameter_has():
    with pytest.raises(TypeError):
        bind(NAMES, DEFAULTS, ("d", 0.1), {"speed": 3})


def test_a_parameter_stays_empty():
    with pytest.raises(TypeError):
        bind(NAMES, DEFAULTS, ("d",), {"seed": 1})
    assert bind([], {}, (), {}) == {}


def test_nothing_that_was_passed_in_is_changed():
    names, defaults, kwargs = ["a", "b"], {"b": [0]}, {"a": 1}
    got = bind(names, defaults, (), kwargs)
    assert names == ["a", "b"] and defaults == {"b": [0]} and kwargs == {"a": 1}
    assert got["b"] is defaults["b"]


def test_it_agrees_with_python_itself():
    def f(a, b, c=30, d=None): ...

    signature = inspect.signature(f)
    defaults = {"c": 30, "d": None}
    for count in range(6):
        for size in range(4):
            for names in itertools.combinations("abcdx", size):
                args, kwargs = tuple(range(count)), {n: n * 2 for n in names}
                try:
                    want = signature.bind(*args, **kwargs)
                    want.apply_defaults()
                except TypeError:
                    with pytest.raises(TypeError):
                        bind(list("abcd"), defaults, args, kwargs)
                else:
                    assert bind(list("abcd"), defaults, args, kwargs) == want.arguments
