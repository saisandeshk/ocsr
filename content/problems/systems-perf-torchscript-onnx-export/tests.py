from _load import load_solution

mod = load_solution(__file__)
Traced, trace, differs = mod.Traced, mod.trace, mod.differs


def replay(program, result, *inputs):
    values = {f"x{i}": x for i, x in enumerate(inputs)}
    for name, op, a, b in program:
        a, b = values.get(a, a), values.get(b, b)
        values[name] = a + b if op == "add" else a * b
    return values.get(result, result)


def test_two_steps_are_written_down():
    assert trace(lambda a, b: (a + b) * a, 2, 3) == (
        [("v0", "add", "x0", "x1"), ("v1", "mul", "v0", "x0")],
        "v1",
    )


def test_plain_numbers_stand_on_either_side():
    program, result = trace(lambda x: 3 * x + 5, 2)
    assert (
        program == [("v0", "mul", 3, "x0"), ("v1", "add", "v0", 5)] and result == "v1"
    )
    assert trace(lambda x: 1 + x * 4, 2)[0] == [
        ("v0", "mul", "x0", 4),
        ("v1", "add", 1, "v0"),
    ]


def test_the_values_are_computed_on_the_way():
    seen = []

    def f(x):
        y = x * 10
        seen.append(y.value)
        return y + x

    program, result = trace(f, 7)
    assert seen == [70] and replay(program, result, 2) == 22


def test_a_comparison_is_a_plain_answer_and_leaves_no_line():
    answers = []

    def f(a, b):
        answers.extend([a > b, a > 1, b > a])
        return a + b

    program, _ = trace(f, 2, 3)
    assert (
        answers == [False, True, True]
        and all(type(x) is bool for x in answers)
        and len(program) == 1
    )


def test_a_loop_is_written_down_round_by_round():
    def power(x, n):
        out = 1
        while n > 0:
            out, n = out * x, n + -1
        return out

    program, result = trace(power, 2, 3)
    assert replay(program, result, 5, 3) == 125 and replay(program, result, 5, 2) == 125


def test_an_input_or_a_constant_can_be_the_result():
    assert trace(lambda a, b: b, 1, 2) == ([], "x1") and trace(lambda a: 42, 1) == (
        [],
        42,
    )


def test_every_recording_begins_with_an_empty_program():
    f = lambda x: x * 2
    assert trace(f, 1) == trace(f, 1) == ([("v0", "mul", "x0", 2)], "v0")


def test_the_other_branch_is_found():
    def larger(a, b):
        return a * 1 if a > b else b * 1

    others = [(1, 2), (5, 3), (4, 4), (9, 0)]
    assert differs(larger, (0, 1), others) == [(5, 3), (9, 0)]
    assert differs(larger, (1, 0), others) == [(1, 2)]


def test_a_function_without_branches_never_differs():
    assert (
        differs(lambda a, b: a * a + b * 3, (1, 1), [(i, 7 + -i) for i in range(6)])
        == []
    )
