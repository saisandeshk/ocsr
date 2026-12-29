import copy
import random

from _load import load_solution

mod = load_solution(__file__)
Block, run, successors = mod.Block, mod.run, mod.successors
dominators, frontiers, to_ssa = mod.dominators, mod.frontiers, mod.to_ssa


def shape(**after):
    """A program without steps: a="bc" means that block a goes on to b or c."""
    ends = {0: ("return", 0), 1: ("jump",), 2: ("if", 0)}
    return {name: Block([], (*ends[len(to)], *to)) for name, to in after.items()}


def reached(program, without=None):
    first = next(iter(program))
    seen, work = set(), [first] if first != without else []
    while work:
        name = work.pop()
        if name not in seen:
            seen.add(name)
            work += [b for b in successors(program[name]) if b != without]
    return seen


def slow_dominators(program):
    """d dominates b if b cannot be reached any more without d."""
    left = {d: reached(program, without=d) for d in program}
    return {b: {d for d in program if b not in left[d]} for b in program}


def slow_frontiers(program):
    over = slow_dominators(program)
    edges = [(p, b) for p in program for b in successors(program[p])]
    return {
        d: {b for p, b in edges if d in over[p] and d not in over[b] - {b}}
        for d in program
    }


def random_program(rng, blocks=10):
    """Three variables with a value, and random steps and jumps.

    Only what can be reached.
    """
    names = [f"b{i}" for i in range(blocks)]
    program = {
        "b0": Block([(v, "set", rng.randint(0, 5)) for v in "xyz"], ("jump", "b1"))
    }
    for name in names[1:]:
        steps = [
            (
                rng.choice("xyz"),
                rng.choice("+-<"),
                rng.choice("xyzp"),
                rng.choice(["x", 2]),
            )
            for _ in range(rng.randint(0, 2))
        ]
        targets = rng.choices(names[1:], k=2)
        ends = [("jump", targets[0]), ("return", rng.choice("xyzp"))]
        ends += 3 * [("if", rng.choice("xyzp"), *targets)]
        program[name] = Block(steps, rng.choice(ends))
    kept = reached(program)
    return {name: block for name, block in program.items() if name in kept}


def old(name):
    return name.split(".")[0]


def check_form(program, ssa, params):
    """Written once, written before it is read, and the same steps as before."""
    assert list(ssa) == list(program)
    over = slow_dominators(program)
    place = {p: ("", -1) for p in params}
    for name, block in ssa.items():
        for i, (target, *_) in enumerate(block.steps):
            assert target not in place, f"{target} is written twice"
            place[target] = (name, i)

    def visible(variable, name, i):
        where, at = place[variable]
        return where == "" or (at < i if where == name else where in over[name])

    for name, block in ssa.items():
        phis = [s for s in block.steps if s[1] == "phi"]
        rest = block.steps[len(phis) :]
        assert all(step[1] != "phi" for step in rest)
        assert [old(s[0]) for s in phis] == sorted({old(s[0]) for s in phis})
        for _, _, sources in phis:
            assert set(sources) == {
                p for p in program if name in successors(program[p])
            }
            assert all(s is None or visible(s, p, 10**9) for p, s in sources.items())
        for i, (_, _, *args) in enumerate(rest, len(phis)):
            assert all(visible(a, name, i) for a in args if isinstance(a, str))
        same = [
            tuple(old(x) if isinstance(x, str) else x for x in step) for step in rest
        ]
        assert same == program[name].steps
        assert block.end[0] == program[name].end[0]
        assert successors(block) == successors(program[name])


def phi_places(ssa):
    return {
        (name, old(s[0])) for name, b in ssa.items() for s in b.steps if s[1] == "phi"
    }


DIAMOND = shape(a="bc", b="d", c="d", d="")
LOOP = shape(a="b", b="cd", c="b", d="")


def test_dominators_of_a_branch_and_of_a_loop():
    assert dominators(DIAMOND) == {
        "a": {"a"},
        "b": set("ab"),
        "c": set("ac"),
        "d": set("ad"),
    }
    assert dominators(LOOP) == {
        "a": {"a"},
        "b": set("ab"),
        "c": set("abc"),
        "d": set("abd"),
    }


def test_dominators_of_random_graphs():
    rng = random.Random(1)
    for _ in range(60):
        program = random_program(rng, rng.randint(2, 9))
        assert dominators(program) == slow_dominators(program)


def test_the_frontier_is_where_the_ways_meet():
    assert frontiers(DIAMOND) == {"a": set(), "b": {"d"}, "c": {"d"}, "d": set()}
    assert frontiers(LOOP) == {"a": set(), "b": {"b"}, "c": {"b"}, "d": set()}
    alone = shape(a="b", b="bc", c="")
    assert frontiers(alone) == {"a": set(), "b": {"b"}, "c": set()}


def test_frontiers_of_random_graphs():
    rng = random.Random(2)
    for _ in range(60):
        program = random_program(rng, rng.randint(2, 9))
        assert frontiers(program) == slow_frontiers(program)


def test_a_straight_program_only_gets_new_names():
    program = {
        "a": Block(
            [("x", "set", 1), ("x", "+", "x", "p"), ("p", "*", "x", "x")],
            ("return", "p"),
        )
    }
    ssa = to_ssa(program, ["p"])
    check_form(program, ssa, ["p"])
    assert phi_places(ssa) == set()
    assert run(ssa, {"p": 4}) == 25


def test_a_branch_needs_one_phi_where_it_ends():
    program = {
        "a": Block([("x", "set", 1), ("y", "set", 5)], ("if", "p", "b", "c")),
        "b": Block([("x", "+", "x", 1)], ("jump", "d")),
        "c": Block([], ("jump", "d")),
        "d": Block([("x", "*", "x", "y")], ("return", "x")),
    }
    ssa = to_ssa(program, ["p"])
    check_form(program, ssa, ["p"])
    assert phi_places(ssa) == {("d", "x")}
    assert [run(ssa, {"p": p}) for p in (0, 1)] == [5, 10]


def test_a_loop_that_swaps_two_variables():
    program = {
        "a": Block([("x", "set", 0), ("y", "set", 1)], ("jump", "h")),
        "h": Block([], ("if", "n", "l", "e")),
        "l": Block(
            [
                ("t", "+", "x", "y"),
                ("x", "set", "y"),
                ("y", "set", "t"),
                ("n", "-", "n", 1),
            ],
            ("jump", "h"),
        ),
        "e": Block([], ("return", "x")),
    }
    ssa = to_ssa(program, ["n"])
    check_form(program, ssa, ["n"])
    assert phi_places(ssa) == {("h", v) for v in "nxyt"}
    assert next(s for s in ssa["h"].steps if old(s[0]) == "t")[2]["a"] is None
    assert run(ssa, {"n": 50}) == run(program, {"n": 50}) == 12586269025


def test_a_phi_can_make_another_phi_necessary():
    program = shape(a="bf", b="cd", c="e", d="e", e="g", f="g", g="")
    program["c"].steps.append(("x", "set", 7))
    program["a"].steps.append(("x", "set", 3))
    program["g"] = Block([], ("return", "x"))
    ssa = to_ssa(program)
    check_form(program, ssa, [])
    assert phi_places(ssa) == {("e", "x"), ("g", "x")}


def test_random_programs_do_the_same_in_the_new_form():
    rng, results = random.Random(3), set()
    for _ in range(150):
        program = random_program(rng)
        before = copy.deepcopy(program)
        ssa = to_ssa(program, ["p"])
        assert program == before
        check_form(program, ssa, ["p"])
        edge, expected = slow_frontiers(program), set()
        for v in "xyz":
            work = [b for b in program if any(s[0] == v for s in program[b].steps)]
            while work:
                new = {(b, v) for b in edge[work.pop()]} - expected
                expected |= new
                work += [b for b, _ in new]
        assert phi_places(ssa) == expected
        for p in (0, 3):
            results.add(run(program, {"p": p}, limit=60))
            assert run(ssa, {"p": p}, limit=60) == run(program, {"p": p}, limit=60)
    assert len(results) > 8
