import itertools

from _load import load_solution

mod = load_solution(__file__)
failure, power_invariant = mod.failure, mod.power_invariant


def all_states(**ranges):
    for values in itertools.product(*ranges.values()):
        yield dict(zip(ranges, values))


# Division by subtracting: q, r = 0, a; while r >= b: q, r = q + 1, r - b
DIVISION = {
    "start": lambda s: s["a"] >= 0 and s["b"] > 0 and s["q"] == 0 and s["r"] == s["a"],
    "guard": lambda s: s["r"] >= s["b"],
    "body": lambda s: {**s, "q": s["q"] + 1, "r": s["r"] - s["b"]},
    "goal": lambda s: s["a"] == s["q"] * s["b"] + s["r"] and 0 <= s["r"] < s["b"],
}


def small():
    return all_states(a=range(-2, 7), b=range(-1, 4), q=range(-2, 7), r=range(-3, 7))


def division(invariant):
    return failure(small(), **DIVISION, invariant=invariant)


def fast_power(x, n):
    """All states at the head of the loop in a real run."""
    s = {"x": x, "n": n, "r": 1, "b": x, "e": n}
    yield s
    while s["e"] > 0:
        s = power_body(s)
        yield s


def power_body(s):
    r = s["r"] * s["b"] if s["e"] % 2 else s["r"]
    return {**s, "r": r, "b": s["b"] ** 2, "e": s["e"] // 2}


def power_failure(invariant):
    states = all_states(
        x=range(-2, 4), n=range(5), r=range(-8, 10), b=range(-3, 10), e=range(-2, 5)
    )
    return failure(
        states,
        start=lambda s: (s["r"], s["b"], s["e"]) == (1, s["x"], s["n"]),
        guard=lambda s: s["e"] > 0,
        body=power_body,
        goal=lambda s: s["r"] == s["x"] ** s["n"],
        invariant=invariant,
    )


def test_an_invariant_that_proves_the_division():
    def good(s):
        return s["a"] == s["q"] * s["b"] + s["r"] and s["r"] >= 0 and s["b"] > 0

    assert division(good) is None


def test_an_invariant_has_to_hold_at_the_start():
    assert division(lambda s: s["q"] > 0) == ("start", dict(a=0, b=1, q=0, r=0))
    assert division(lambda s: False)[0] == "start"


def test_an_invariant_has_to_survive_a_round():
    # r = a holds before the first round only.
    kind, s = division(lambda s: s["r"] == s["a"])
    assert kind == "step" and s["r"] == s["a"] and s["r"] >= s["b"]


def test_an_invariant_has_to_lead_to_the_goal():
    # What is always true survives everything, and says nothing at the end.
    assert division(lambda s: True)[0] == "goal"
    kind, s = division(lambda s: s["a"] == s["q"] * s["b"] + s["r"])
    assert kind == "goal" and s["r"] < s["b"] and (s["r"] < 0 or s["b"] <= 0)


def test_only_states_with_a_true_guard_make_a_round():
    # Below zero nothing is claimed, and there the loop does not run.
    found = failure(
        all_states(i=range(-3, 4)),
        start=lambda s: s["i"] == 3,
        guard=lambda s: s["i"] > 0,
        body=lambda s: {"i": s["i"] - 1},
        goal=lambda s: s["i"] == 0,
        invariant=lambda s: s["i"] >= 0,
    )
    assert found is None


def test_a_true_claim_can_be_too_weak_to_survive():
    # i goes 0, 2, 4, ... and never becomes 5, but from 3 it would.
    found = failure(
        all_states(i=range(10)),
        start=lambda s: s["i"] == 0,
        guard=lambda s: s["i"] < 8,
        body=lambda s: {"i": s["i"] + 2},
        goal=lambda s: s["i"] != 5,
        invariant=lambda s: s["i"] != 5,
    )
    assert found == ("step", {"i": 3})


def test_the_demands_are_asked_in_their_order():
    # i = 0 breaks "goal", i = 1 breaks "step" and i = 2 breaks "start".
    parts = dict(
        guard=lambda s: s["i"] == 1,
        body=lambda s: {"i": 7},
        goal=lambda s: s["i"] != 0,
        invariant=lambda s: s["i"] < 2,
    )
    states = [{"i": 0}, {"i": 1}, {"i": 2}]
    found = failure(iter(states), start=lambda s: s["i"] == 2, **parts)
    assert found == ("start", {"i": 2})
    found = failure(iter(states), start=lambda s: s["i"] == 0, **parts)
    assert found == ("step", {"i": 1})
    found = failure(iter(states[:1]), start=lambda s: False, **parts)
    assert found == ("goal", {"i": 0})
    assert failure([], start=lambda s: True, **parts) is None


def test_the_power_invariant_holds_in_real_runs():
    for x, n in itertools.product(range(-3, 6), range(12)):
        assert all(power_invariant(s) for s in fast_power(x, n))


def test_the_power_invariant_proves_the_loop():
    assert power_failure(power_invariant) is None
