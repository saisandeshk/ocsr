import pytest
from _load import load_solution

remember = load_solution(__file__).remember


def counted(answer=lambda *args, **kwargs: (args, kwargs)):
    """A function with a memory, and the list of the calls that got through
    to the old one."""
    calls = []

    @remember
    def f(*args, **kwargs):
        calls.append((args, kwargs))
        return answer(*args, **kwargs)

    return f, calls


def test_the_second_time_the_old_function_is_not_called():
    f, calls = counted(lambda x: x * x)
    assert [f(3), f(3), f(4), f(3)] == [9, 9, 16, 9]
    assert len(calls) == 2


def test_arguments_by_name_in_any_order():
    f, calls = counted(lambda a, b: a - b)
    assert f(a=5, b=2) == f(b=2, a=5) == 3
    assert len(calls) == 1


def test_different_arguments_are_different_questions():
    f, calls = counted()
    assert f(1, 2) != f(2, 1) and f(1) != f(1, 2) and f(a=1) != f(b=1)
    assert len(calls) == 5


def test_nothing_is_an_answer_too():
    f, calls = counted(lambda x: None)
    assert f(1) is None and f(1) is None and len(calls) == 1


def test_an_error_is_not_remembered():
    results = iter([ZeroDivisionError(), 7])

    def sometimes(x):
        value = next(results)
        if isinstance(value, Exception):
            raise value
        return value

    f, calls = counted(sometimes)
    with pytest.raises(ZeroDivisionError):
        f(1)
    assert f(1) == 7 and f(1) == 7 and len(calls) == 2


def test_two_functions_have_two_memories():
    f, _ = counted(lambda x: x + 1)
    g, _ = counted(lambda x: x - 1)
    assert (f(1), g(1)) == (2, 0)


def test_a_function_that_calls_itself():
    @remember
    def fib(n):
        return n if n < 2 else fib(n - 1) + fib(n - 2)

    assert fib(80) == 23416728348467685 and len(fib.answers) == 81


def test_the_name_and_the_description_stay():
    @remember
    def area(r):
        """The area of a circle."""

    assert area.__name__ == "area" and area.__doc__ == "The area of a circle."


def test_one_can_look_at_the_answers_and_forget_them():
    f, calls = counted(lambda x: x)
    f(1)
    assert list(f.answers.values()) == [1]
    f.answers.clear()
    f(1)
    assert len(calls) == 2


def test_decorating_calls_nothing():
    _, calls = counted()
    assert calls == []
