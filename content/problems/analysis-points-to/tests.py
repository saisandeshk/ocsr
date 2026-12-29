import random

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
points_to, may_change = mod.points_to, mod.may_change

KINDS = ("address", "copy", "load", "store")


def by_matrix(program):
    """The same answer from products of matrices: H[a, b] says that a may hold &b."""
    names = sorted({n for _, p, q in program for n in (p, q)})
    at = {n: i for i, n in enumerate(names)}
    one = np.eye(len(names), dtype=int)
    H = np.zeros_like(one)
    while True:
        new = H.copy()
        for kind, p, q in program:
            P, Q = one[at[p]], one[at[q]]
            if kind == "address":
                new += np.outer(P, Q)
            elif kind == "copy":
                new += np.outer(P, Q @ H)
            elif kind == "load":
                new += np.outer(P, Q @ H @ H)
            else:
                new += np.outer(P @ H, Q @ H)
        new = (new > 0).astype(int)
        if (new == H).all():
            return {n: {names[j] for j in np.flatnonzero(H[at[n]])} for n in names}
        H = new


def random_program(rng, n):
    return [
        (rng.choice(KINDS), rng.choice("abcdef"), rng.choice("abcdef"))
        for _ in range(n)
    ]


def test_an_address_and_a_copy_of_it():
    program = [("address", "p", "x"), ("copy", "q", "p")]
    assert points_to(program) == {"p": {"x"}, "x": set(), "q": {"x"}}


def test_a_copy_goes_in_one_direction_only():
    program = [("address", "p", "x"), ("address", "q", "y"), ("copy", "p", "q")]
    got = points_to(program)
    assert got["p"] == {"x", "y"} and got["q"] == {"y"}


def test_a_load_follows_two_arrows():
    # p -> x -> y, so *p holds the address of y.
    program = [("address", "p", "x"), ("address", "x", "y"), ("load", "q", "p")]
    assert points_to(program) == {"p": {"x"}, "x": {"y"}, "q": {"y"}, "y": set()}


def test_a_store_writes_to_all_that_it_may_mean():
    program = [
        ("address", "p", "x"),
        ("address", "p", "y"),
        ("address", "q", "z"),
        ("store", "p", "q"),
    ]
    got = points_to(program)
    assert got["x"] == got["y"] == {"z"} and got["p"] == {"x", "y"}


def test_the_order_of_the_statements_makes_no_difference():
    program = [
        ("load", "r", "p"),
        ("store", "p", "q"),
        ("address", "p", "x"),
        ("address", "q", "y"),
    ]
    assert points_to(program) == points_to(program[::-1])
    assert points_to(program)["r"] == {"y"}


def test_a_long_chain_that_is_written_backward():
    n = 150
    program = [("copy", f"v{i + 1}", f"v{i}") for i in reversed(range(n))]
    program.append(("address", "v0", "x"))
    assert points_to(program)[f"v{n}"] == {"x"}


def test_a_circle_of_copies_comes_to_an_end():
    program = [
        ("copy", "a", "b"),
        ("copy", "b", "c"),
        ("copy", "c", "a"),
        ("address", "b", "x"),
        ("address", "c", "y"),
    ]
    got = points_to(program)
    assert got["a"] == got["b"] == got["c"] == {"x", "y"}


def test_a_variable_may_point_to_itself():
    got = points_to([("address", "p", "p"), ("load", "q", "p"), ("store", "q", "q")])
    assert got == {"p": {"p"}, "q": {"p"}}


def test_a_store_through_a_pointer_to_itself():
    program = [("address", "p", "p"), ("address", "q", "x"), ("store", "p", "q")]
    # After *p = q, p may point to x, so the store may write to x as well.
    assert points_to(program) == {"p": {"p", "x"}, "q": {"x"}, "x": {"x"}}


def test_random_programs_agree_with_matrices():
    rng = random.Random(0)
    for _ in range(200):
        program = random_program(rng, rng.randint(1, 10))
        assert points_to(program) == by_matrix(program), program


def test_nothing_that_really_happens_is_missing():
    # Runs the statements in a random order, with real cells, and looks what they hold.
    rng = random.Random(1)
    for _ in range(100):
        program = random_program(rng, 8)
        may, holds = points_to(program), {}
        for _ in range(60):
            i = rng.randrange(len(program))
            kind, p, q = program[i]
            old = dict(holds)
            if kind == "address":
                holds[p] = q
            elif kind == "copy" and q in holds:
                holds[p] = holds[q]
            elif kind == "load" and holds.get(q) in holds:
                holds[p] = holds[holds[q]]
            elif kind == "store" and p in holds and q in holds:
                holds[holds[p]] = holds[q]
            for name, held in holds.items():
                assert held in may[name]
                if old.get(name) != held:
                    assert i in may_change(program, name)


def test_a_variable_changes_directly_and_through_a_pointer():
    program = [
        ("address", "p", "x"),
        ("copy", "q", "p"),
        ("address", "z", "y"),
        ("store", "q", "z"),
        ("load", "x", "p"),
        ("copy", "y", "x"),
    ]
    assert may_change(program, "x") == [3, 4]
    assert may_change(program, "y") == [5]
    assert may_change(program, "q") == [1]


def test_a_variable_that_the_program_does_not_have():
    assert points_to([]) == {} and may_change([], "x") == []
    assert may_change([("address", "p", "x")], "other") == []
