import pytest
from _load import load_solution

where = load_solution(__file__).where


class Module:
    rate = 0.1

    def train(self): ...

    def name(self): ...


class Linear(Module):
    def __init__(self, size=1):
        self.size = size

    def name(self): ...


def test_what_the_object_has_itself():
    assert where(Linear(5), "size") == ("object", 5)


def test_what_its_class_has():
    assert where(Linear(), "name") == ("Linear", vars(Linear)["name"])


def test_what_a_class_further_up_has():
    assert (
        where(Linear(), "rate") == ("Module", 0.1)
        and where(Linear(), "train")[0] == "Module"
    )


def test_the_object_hides_the_class():
    model, other = Linear(), Linear()
    model.rate = 0.5
    assert where(model, "rate") == ("object", 0.5) and where(other, "rate") == (
        "Module",
        0.1,
    )
    del model.rate
    assert where(model, "rate") == ("Module", 0.1)


def test_a_method_comes_as_the_function_in_the_class():
    assert where(Linear(), "train")[1] is Module.train


def test_an_attribute_that_is_nowhere():
    with pytest.raises(AttributeError):
        where(Linear(), "speed")


def test_nothing_is_a_value_too():
    model = Linear(None)
    assert where(model, "size") == ("object", None)


def test_several_parents_in_the_order_of_python():
    class A:
        x = "A"
        y = "A"

    class Left(A): ...

    class Right(A):
        x = "Right"

    class Both(Left, Right): ...

    assert where(Both(), "x") == ("Right", "Right") and where(Both(), "y") == ("A", "A")


def test_what_every_object_has():
    assert (
        where(Linear(), "__repr__")[0] == "object"
        and where(Linear(), "__init__")[0] == "Linear"
    )


def test_it_only_looks_and_calls_nothing():
    class Careful:
        def __getattr__(self, name):
            raise RuntimeError("somebody searched with getattr")

    with pytest.raises(AttributeError):
        where(Careful(), "x")
