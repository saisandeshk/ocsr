import math
import random

from _load import load_solution

mod = load_solution(__file__)
run, verify, build = mod.run, mod.verify, mod.build

YES, NO = ("ret", "allow"), ("ret", "error")


def call(nr, arch=62):
    return {"arch": arch, "nr": nr}


def test_a_filter_that_only_returns_takes_one_step():
    assert run([YES], call(5)) == ("allow", 1)
    assert run([NO, YES], call(5)) == ("error", 1)


def test_equal_skips_one_way_or_the_other():
    program = [("load", "nr"), ("jeq", 7, 2, 0), NO, NO, YES]
    assert run(program, call(7)) == ("allow", 3)
    assert run(program, call(8)) == ("error", 3) and run(program, call(6))[0] == "error"


def test_greater_or_equal_includes_the_value():
    program = [("load", "nr"), ("jge", 7, 1, 0), NO, YES]
    assert [run(program, call(n))[0] for n in (6, 7, 8)] == ["error", "allow", "allow"]


def test_a_second_load_replaces_the_first():
    program = [("load", "nr"), ("load", "arch"), ("jeq", 62, 0, 1), YES, NO]
    assert run(program, call(1)) == ("allow", 4)
    assert run(program, call(62, arch=3)) == ("error", 4)


def test_good_filters_are_accepted():
    assert verify([YES]) is True
    assert verify([("load", "nr"), ("jeq", 1, 0, 1), YES, NO]) is True
    # Nobody ever comes to the second one, and that is allowed.
    assert verify([YES, NO]) is True


def test_a_jump_may_not_leave_the_program():
    assert verify([("jeq", 1, 0, 1), YES, NO]) is True
    for kind in ("jeq", "jge"):
        assert verify([(kind, 1, 0, 2), YES, NO]) is False
        assert verify([(kind, 1, 2, 0), YES, NO]) is False
        assert verify([(kind, 1, 0, 99), YES]) is False


def test_a_jump_may_not_go_back():
    assert verify([("load", "nr"), ("jeq", 1, -1, 0), YES]) is False
    assert verify([("load", "nr"), ("jge", 1, 0, -2), YES]) is False


def test_the_end_has_to_be_a_verdict():
    assert verify([]) is False
    assert verify([("load", "nr")]) is False
    assert verify([YES, ("load", "nr")]) is False
    assert verify([("load", "nr"), ("jeq", 1, 0, 0)]) is False


def test_unknown_instructions_are_refused():
    for bad in (
        ("store", 1),
        ("load", "time"),
        ("load",),
        ("load", "nr", 0),
        ("jeq", 1, 0),
        ("jgt", 1, 0, 0),
        ("jeq", 1, 0.5, 0),
        ("jeq", 1, None, 0),
        ("ret",),
    ):
        assert verify([bad, YES]) is False, bad


def test_an_empty_list_leaves_the_default():
    program = build({}, "error", arch=62)
    assert verify(program) is True
    assert run(program, call(0))[0] == "error" and run(program, call(0, 3))[0] == "kill"


def test_each_number_gets_its_verdict_and_no_other_does():
    rng = random.Random(0)
    for n in (1, 2, 3, 5, 8, 9, 31, 100):
        verdicts = {rng.randrange(400): rng.choice(["allow", "log"]) for _ in range(n)}
        kept = dict(verdicts)
        program = build(verdicts, "error", arch=62)
        assert verify(program) is True and verdicts == kept
        got = {nr: run(program, call(nr))[0] for nr in range(-1, 401)}
        assert got == {nr: verdicts.get(nr, "error") for nr in range(-1, 401)}


def test_another_processor_is_refused_for_every_number():
    program = build({n: "allow" for n in range(50)}, "allow", arch=62)
    assert {run(program, call(n, arch=3))[0] for n in range(60)} == {"kill"}


def test_no_call_waits_longer_than_the_logarithm():
    for n in (1, 2, 3, 4, 7, 64, 65, 300):
        program = build({5 * i: "allow" for i in range(n)}, "error", arch=62)
        longest = max(run(program, call(nr))[1] for nr in range(-1, 5 * n + 1))
        assert longest <= math.ceil(math.log2(n)) + 5
        assert len(program) <= 4 * n + 10
