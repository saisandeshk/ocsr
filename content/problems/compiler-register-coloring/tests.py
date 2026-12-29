import copy
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
interference, color, allocate, run = mod.interference, mod.color, mod.allocate, mod.run


def straight(*lines):
    """Adds the numbers of the next instructions to a program without jumps."""
    last = len(lines) - 1
    return [(*line, (i + 1,) if i < last else ()) for i, line in enumerate(lines)]


def together(n):
    """n variables that are all needed at the end."""
    lines = [(f"v{i}", "param", (i,)) for i in range(n)]
    lines.append(("s", "copy", (0,)))
    lines += [("s", "+", ("s", f"v{i}")) for i in range(n)]
    return straight(*lines, (None, "return", ("s",)))


GCD = [
    ("a", "param", (0,), (1,)),
    ("b", "param", (1,), (2,)),
    (None, "if<", ("a", "b"), (3, 5)),
    ("b", "-", ("b", "a"), (4,)),
    ("steps", "+", ("a", "b"), (2,)),
    (None, "if<", ("b", "a"), (6, 7)),
    ("a", "-", ("a", "b"), (2,)),
    (None, "return", ("a",), ()),
]


def circle(n):
    return {f"p{i}": {f"p{(i + 1) % n}", f"p{(i - 1) % n}"} for i in range(n)}


def check(graph, k, colors, spilled):
    assert colors.keys() | spilled == graph.keys() and not colors.keys() & spilled
    assert all(0 <= c < k for c in colors.values())
    assert all(colors[a] != colors.get(b) for a in colors for b in graph[a])


def names(program):
    return {x for t, _, args, _ in program for x in (t, *args) if isinstance(x, str)}


def test_variables_that_are_needed_together_are_neighbors():
    program = straight(
        ("a", "param", (0,)),
        ("b", "+", ("a", 1)),
        ("c", "+", ("a", "b")),
        ("d", "*", ("c", "c")),
        (None, "return", ("d",)),
    )
    assert interference(program) == {"a": {"b"}, "b": {"a"}, "c": set(), "d": set()}
    assert list(interference(program)) == list("abcd")


def test_a_target_that_nobody_reads_needs_a_place_too():
    program = straight(
        ("a", "param", (0,)), ("unused", "copy", (5,)), (None, "return", ("a",))
    )
    assert interference(program) == {"a": {"unused"}, "unused": {"a"}}


def test_a_copy_can_share_the_register_of_its_source():
    program = straight(
        ("a", "param", (0,)),
        ("b", "copy", ("a",)),
        ("c", "+", ("b", 1)),
        ("d", "+", ("a", "b")),
        ("d", "+", ("d", "c")),
        (None, "return", ("d",)),
    )
    assert interference(program) == {
        "a": {"c"}, "b": {"c"}, "c": {"a", "b", "d"}, "d": {"c"}
    }  # fmt: skip
    program[1] = ("b", "+", ("a", 0), (2,))
    assert interference(program)["a"] == {"b", "c"}


def test_neighbors_get_different_colors():
    graph = {"a": {"b", "c"}, "b": {"a", "c"}, "c": {"a", "b"}, "d": set()}
    before = copy.deepcopy(graph)
    colors, spilled = color(graph, 3)
    check(graph, 3, colors, spilled)
    assert spilled == set() and graph == before
    colors, spilled = color(graph, 2)
    check(graph, 2, colors, spilled)
    assert len(spilled) == 1 and "d" in colors


def test_a_circle_of_four_needs_only_two_colors():
    for n in (4, 6, 10):
        colors, spilled = color(circle(n), 2)
        check(circle(n), 2, colors, spilled)
        assert spilled == set()
    assert len(color(circle(5), 2)[1]) == 1


def test_what_should_be_kept_is_given_up_last():
    graph = {v: set("abcde") - {v} for v in "abcde"}
    for keep in ("ab", "cde", "bd"):
        colors, spilled = color(graph, 3, frozenset(keep))
        check(graph, 3, colors, spilled)
        assert len(spilled) == 2 and not spilled & set(keep)


def test_graphs_with_few_neighbors_never_spill():
    rng = random.Random(1)
    for _ in range(40):
        n, k = rng.randint(1, 25), rng.randint(1, 5)
        graph = {i: set() for i in range(n)}
        for i in range(n):
            for j in rng.sample(range(i), min(i, rng.randrange(k))):
                graph[i].add(j)
                graph[j].add(i)
        order = rng.sample(range(n), n)
        graph = {f"v{i}": {f"v{j}" for j in graph[i]} for i in order}
        colors, spilled = color(graph, k)
        check(graph, k, colors, spilled)
        assert spilled == set()


def test_a_program_that_fits_does_not_use_the_memory():
    program = allocate(GCD, 3)
    assert len(program) == len(GCD) and names(program) <= {"r0", "r1", "r2"}
    assert run(program, [84, 36]) == (12, 0)
    assert run(allocate(together(5), 6), [1, 2, 3, 4, 5]) == (15, 0)


@pytest.mark.parametrize("k", [2, 3, 4])
def test_ten_values_at_once_go_through_few_registers(k):
    program = together(10)
    before = copy.deepcopy(program)
    result = allocate(program, k)
    assert names(result) <= {f"r{i}" for i in range(k)}
    total, used = run(result, list(range(1, 11)))
    assert total == 55 and used >= 2 * (11 - k)
    assert program == before


def test_random_programs_keep_their_result():
    rng = random.Random(5)
    for _ in range(40):
        variables = "abcdefg"
        program = [(v, "param", (i,), (i + 1,)) for i, v in enumerate(variables)]
        for _ in range(20):
            i = len(program)
            if rng.random() < 0.25:
                line = (
                    None,
                    "if<",
                    tuple(rng.choices(variables, k=2)),
                    (i + 1, min(i + 3, 27)),
                )
            else:
                op = rng.choice(["+", "-", "*", "copy"])
                args = [
                    rng.choice([*variables, 3]) for _ in range(1 if op == "copy" else 2)
                ]
                line = (rng.choice(variables), op, tuple(args), (i + 1,))
            program.append(line)
        program.append((None, "return", (rng.choice(variables),), ()))
        params = [rng.randint(-3, 3) for _ in variables]
        for k in (2, 3, 5, 7):
            result = allocate(program, k)
            assert names(result) <= {f"r{i}" for i in range(k)}
            assert run(result, params)[0] == run(program, params)[0]
