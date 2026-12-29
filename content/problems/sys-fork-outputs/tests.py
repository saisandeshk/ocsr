import copy
import random

from _load import load_solution

mod = load_solution(__file__)
processes, outputs = mod.processes, mod.outputs

FORK, WAIT, EXIT = ("fork", []), ("wait",), ("exit",)


def say(text):
    return ("print", text)


def mixed(a, b):
    if not a or not b:
        return {a + b}
    return {a[0] + rest for rest in mixed(a[1:], b)} | {
        b[0] + r for r in mixed(a, b[1:])
    }


def by_mixing(program):
    """All outputs of a program without wait whose texts have one letter."""
    if not program or program[0][0] == "exit":
        return {""}
    (kind, arg), *rest = program
    if kind == "print":
        return {arg + end for end in by_mixing(rest)}
    child, parent = by_mixing([*arg, *rest]), by_mixing(rest)
    return {text for a in child for b in parent for text in mixed(a, b)}


def test_processes_counts_every_copy():
    assert processes([]) == 1
    assert processes([say("a"), WAIT]) == 1
    assert [processes([FORK] * n) for n in range(6)] == [1, 2, 4, 8, 16, 32]


def test_processes_stops_at_an_exit():
    child = ("fork", [say("x"), EXIT, FORK])
    assert processes([child] * 5) == 6
    assert processes([FORK, EXIT, FORK]) == 2
    assert processes([("fork", [FORK, EXIT]), FORK]) == 4


def test_a_program_without_fork_prints_one_text():
    assert outputs([]) == {""}
    assert outputs([say("ab"), WAIT, say(""), say("c")]) == {"abc"}
    assert outputs([say("a"), EXIT, say("b")]) == {"a"}


def test_parent_and_child_mix_in_every_way():
    program = [say("1"), ("fork", [say("x"), say("y"), EXIT]), say("a")]
    assert outputs(program) == {"1axy", "1xay", "1xya"}


def test_a_child_without_exit_goes_on_like_the_parent():
    assert outputs([("fork", [say("b")]), say("c")]) == {"bcc", "cbc"}
    assert outputs([FORK, say("a"), say("b")]) == {"aabb", "abab"}


def test_texts_are_printed_in_one_piece():
    program = [("fork", [say("child "), EXIT]), say("parent ")]
    assert outputs(program) == {"child parent ", "parent child "}


def test_wait_holds_the_parent_until_the_child_has_ended():
    child = ("fork", [say("x"), say("y"), EXIT])
    assert outputs([child, say("a"), WAIT, say("b")]) == {"axyb", "xayb", "xyab"}
    assert outputs([child, WAIT, WAIT, say("b")]) == {"xyb"}


def test_one_wait_collects_only_one_of_two_children():
    kids = [("fork", [say(c), EXIT]) for c in "xy"]
    assert outputs([*kids, WAIT, say("a")]) == {"xya", "yxa", "xay", "yax"}
    assert outputs([*kids, WAIT, WAIT, say("a")]) == {"xya", "yxa"}


def test_nobody_waits_for_a_grandchild():
    grandchild = ("fork", [say("g"), EXIT])
    program = [("fork", [grandchild, say("c"), EXIT]), WAIT, say("p")]
    assert outputs(program) == {"gcp", "cgp", "cpg"}
    assert outputs([("fork", [grandchild, say("c"), EXIT]), WAIT, WAIT, say("p")]) == {
        "gcp", "cgp", "cpg"
    }  # fmt: skip


def test_random_programs_agree_with_mixing_the_texts():
    def make(rng, depth):
        steps = []
        for _ in range(rng.randint(1, 3)):
            if depth and rng.random() < 0.5:
                steps.append(("fork", make(rng, depth - 1)))
            else:
                steps.append(rng.choice([say("a"), say("b"), say("c"), EXIT]))
        return steps

    rng, seen = random.Random(3), 0
    while seen < 60:
        program = make(rng, 2)
        if processes(program) <= 4:
            assert outputs(program) == by_mixing(program)
            seen += 1


def test_eight_processes_are_not_too_many():
    program = [FORK, say("0"), FORK, say("1"), FORK, say("2")]
    before = copy.deepcopy(program)
    assert outputs(program) == by_mixing(program)
    assert program == before
