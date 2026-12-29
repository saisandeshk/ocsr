import random
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
holds, negate = mod.holds, mod.negate

WORDS = {"not", "and", "or", "if", "all", "some"}


def python(f):
    """The formula as a line of Python."""
    kind, *parts = f
    if kind not in WORDS:
        return f"(({', '.join(parts)},) in facts['{kind}'])"
    if kind in ("all", "some"):
        word = "all" if kind == "all" else "any"
        return f"{word}(map(lambda {parts[0]}: {python(parts[1])}, things))"
    if kind == "not":
        return f"(not {python(parts[0])})"
    a, b = map(python, parts)
    return f"({b} if {a} else True)" if kind == "if" else f"({a} {kind} {b})"


def by_python(f, things, facts):
    return eval(python(f), {"things": things, "facts": facts})


def random_formula(rng, depth, names=()):
    if names and (depth == 0 or rng.random() < 0.15):
        if rng.random() < 0.5:
            return ("tall", rng.choice(names))
        return ("knows", rng.choice(names), rng.choice(names))
    kind = rng.choice(["all", "some", "not", "and", "or", "if"]) if names else "all"
    if not names and rng.random() < 0.5:
        kind = "some"
    if kind in ("all", "some"):
        x = rng.choice("xyz")
        return (kind, x, random_formula(rng, max(depth - 1, 0), (*names, x)))
    many = 1 if kind == "not" else 2
    return (kind, *(random_formula(rng, max(depth - 1, 0), names) for _ in range(many)))


def random_world(rng):
    things = list("pqr")[: rng.randint(0, 3)]
    pairs = {p for p in product(things, repeat=2) if rng.random() < 0.5}
    return things, {
        "knows": pairs,
        "tall": {(t,) for t in things if rng.random() < 0.5},
    }


def faults(f):
    """The parts of a formula that must not be in the result."""
    kind, *parts = f
    if kind not in WORDS:
        return []
    if kind in ("all", "some"):
        return faults(parts[1])
    if kind == "not":
        return [f] if parts[0][0] in WORDS else []
    return ([f] if kind == "if" else []) + faults(parts[0]) + faults(parts[1])


def test_all_and_some_look_at_every_thing():
    facts = {"red": {("a",), ("b",)}, "blue": set()}
    assert holds(("all", "x", ("red", "x")), ["a", "b"], facts)
    assert not holds(("all", "x", ("red", "x")), ["a", "b", "c"], facts)
    assert holds(("some", "x", ("red", "x")), ["c", "b"], facts)
    assert not holds(("some", "x", ("blue", "x")), ["a", "b"], facts)


def test_the_order_of_all_and_some_matters():
    each = ("all", "x", ("some", "y", ("less", "x", "y")))
    one = ("some", "y", ("all", "x", ("less", "x", "y")))
    circle = {"less": {(0, 1), (1, 2), (2, 0)}}
    assert holds(each, [0, 1, 2], circle) and not holds(one, [0, 1, 2], circle)


def test_an_empty_world_has_all_and_has_nobody():
    no = ("and", ("odd", "x"), ("not", ("odd", "x")))
    assert holds(("all", "x", no), [], {"odd": set()}) is True
    assert holds(("some", "x", ("odd", "x")), [], {"odd": set()}) is False


def test_the_innermost_variable_counts():
    f = ("some", "x", ("and", ("odd", "x"), ("all", "x", ("small", "x"))))
    facts = {"odd": {(1,)}, "small": {(1,), (2,)}}
    assert holds(f, [1, 2], facts) and not holds(f, [1, 2, 3], facts)


def test_random_sentences_agree_with_python():
    rng = random.Random(0)
    for _ in range(300):
        f = random_formula(rng, 4)
        world = random_world(rng)
        assert holds(f, *world) == by_python(f, *world), (f, world)


def test_the_opposite_of_each_word():
    P, Q = ("P", "x"), ("Q", "x")
    around = lambda f: ("some", "x", f)
    want = {
        P: ("not", P),
        ("not", P): P,
        ("and", P, Q): ("or", ("not", P), ("not", Q)),
        ("or", P, Q): ("and", ("not", P), ("not", Q)),
        ("if", P, Q): ("and", P, ("not", Q)),
        ("all", "y", P): ("some", "y", ("not", P)),
    }
    for f, opposite in want.items():
        assert negate(around(f)) == ("all", "x", opposite)


def test_the_definition_of_a_limit_is_turned_around():
    near, close = ("near", "x", "d"), ("close", "x", "e")
    f = ("all", "e", ("some", "d", ("all", "x", ("if", near, close))))
    want = ("some", "e", ("all", "d", ("some", "x", ("and", near, ("not", close)))))
    assert negate(f) == want


def test_a_condition_with_a_not_inside_is_cleaned_as_well():
    P, Q = ("P", "x"), ("Q", "x")
    f = ("all", "x", ("if", ("not", ("and", P, Q)), ("if", P, Q)))
    want = (
        "some",
        "x",
        ("and", ("or", ("not", P), ("not", Q)), ("and", P, ("not", Q))),
    )
    assert negate(f) == want
    assert negate(("not", ("all", "x", ("if", P, Q)))) == (
        "all",
        "x",
        ("or", ("not", P), Q),
    )


def test_the_opposite_is_true_exactly_when_the_sentence_is_false():
    rng = random.Random(1)
    for _ in range(300):
        f = random_formula(rng, 5)
        opposite = negate(f)
        assert faults(opposite) == [], opposite
        for _ in range(4):
            world = random_world(rng)
            assert by_python(opposite, *world) != by_python(f, *world), (f, world)
