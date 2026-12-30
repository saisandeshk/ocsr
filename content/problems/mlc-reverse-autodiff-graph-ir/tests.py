import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
backward = mod.backward

OPS = {
    "add": np.add,
    "sub": np.subtract,
    "mul": np.multiply,
    "neg": np.negative,
    "exp": np.exp,
    "relu": lambda a: np.maximum(a, 0.0),
    "step": lambda a: np.where(np.asarray(a) > 0, 1.0, 0.0),
    "ones": np.ones_like,
}


def run(program, inputs):
    values = dict(inputs)
    for name, op, *args in program:
        assert name not in values, f"{name} is written twice"
        values[name] = OPS[op](*(values[x] for x in args))
    return values


def slopes(program, loss, inputs):
    lines, gradients = backward(program, loss, list(inputs))
    values = run(program + lines, inputs)
    return {x: values[g] for x, g in gradients.items()}


def test_one_product_gives_each_factor_the_other_one():
    lines, gradients = backward([("y", "mul", "a", "b")], "y", ["a", "b"])
    assert lines[0][1:] == ("ones", "y")
    assert slopes([("y", "mul", "a", "b")], "y", {"a": 3.0, "b": 5.0}) == {
        "a": 5.0,
        "b": 3.0,
    }


def test_the_wanted_name_can_be_the_second_factor():
    program = [("y", "mul", "c", "a")]
    lines, gradients = backward(program, "y", ["a"])
    values = run(program + lines, {"c": 7.0, "a": 2.0})
    assert len(lines) == 2 and values[gradients["a"]] == 7.0


def test_a_name_that_is_used_twice_gets_the_sum():
    program = [("p", "mul", "a", "b"), ("s", "add", "p", "a"), ("f", "mul", "s", "s")]
    assert slopes(program, "f", {"a": 3.0, "b": 2.0}) == {"a": 54.0, "b": 54.0}


def test_signs_of_a_difference_and_of_neg():
    program = [("d", "sub", "a", "b"), ("n", "neg", "d"), ("y", "mul", "n", "c")]
    assert slopes(program, "y", {"a": 1.0, "b": 2.0, "c": 7.0}) == {
        "a": -7.0,
        "b": 7.0,
        "c": 1.0,
    }


def test_exp_and_relu_against_small_differences():
    program = [
        ("p", "mul", "a", "b"),
        ("e", "exp", "p"),
        ("r", "relu", "a"),
        ("s", "sub", "e", "r"),
        ("y", "mul", "s", "b"),
    ]
    for a, b in ((0.7, -0.4), (-0.3, 1.2)):
        got = slopes(program, "y", {"a": a, "b": b})
        f = lambda a, b: (math.exp(a * b) - max(a, 0.0)) * b
        h = 1e-6
        assert math.isclose(
            got["a"], (f(a + h, b) - f(a - h, b)) / (2 * h), rel_tol=1e-6
        )
        assert math.isclose(
            got["b"], (f(a, b + h) - f(a, b - h)) / (2 * h), rel_tol=1e-6
        )


def test_arrays_go_through_number_by_number():
    a, b = np.array([1.0, -2.0, 3.0]), np.array([0.5, 1.0, 2.0])
    got = slopes([("r", "relu", "a"), ("y", "mul", "r", "b")], "y", {"a": a, "b": b})
    assert got["a"].tolist() == [0.5, 0.0, 2.0] and got["b"].tolist() == [1.0, 0.0, 3.0]


def test_only_what_leads_to_a_wanted_name_is_written():
    program = [
        ("e", "exp", "b"),
        ("p", "mul", "a", "e"),
        ("q", "mul", "b", "b"),
        ("y", "add", "p", "q"),
    ]
    lines, gradients = backward(program, "y", ["a"])
    read = {x for _, _, *args in lines for x in args}
    assert all(name in read or name in gradients.values() for name, *_ in lines)
    # ones of y, and the product with e. Nothing for b.
    assert len(lines) == 2


def test_a_name_without_influence_has_none():
    program = [("y", "mul", "a", "a"), ("z", "exp", "b")]
    lines, gradients = backward(program, "y", ["a", "b"])
    assert gradients["b"] is None and gradients["a"] is not None
    assert backward(program, "y", ["b"]) == ([], {"b": None})


def test_the_result_can_be_differentiated_again():
    # x ** 4: 4 x ** 3, 12 x ** 2 and 24 x at 3.
    program = [("s", "mul", "x", "x"), ("y", "mul", "s", "s")]
    loss, seen = "y", []
    for _ in range(3):
        lines, gradients = backward(program, loss, ["x"])
        program, loss = program + lines, gradients["x"]
        seen.append(run(program, {"x": 3.0})[loss])
    assert seen == [108.0, 108.0, 72.0]


def test_the_program_that_is_passed_in_stays():
    program = [("y", "mul", "a", "a")]
    backward(program, "y", ["a"])
    assert program == [("y", "mul", "a", "a")]
