import itertools
import math
import random

from _load import load_solution

mod = load_solution(__file__)
broken, can_replace, compare = mod.broken, mod.can_replace, mod.compare

NUMBERS, RESULTS = list(range(-3, 10)), list(range(-10, 11))


def always(x):
    return True


# A whole root: for squares only, rounded down, or anything close.
EXACT = (lambda x: x in (0, 1, 4, 9), lambda x, r: r >= 0 and r * r == x)
FLOOR = (lambda x: x >= 0, lambda x, r: r >= 0 and r * r <= x < (r + 1) ** 2)
CLOSE = (lambda x: x >= 0, lambda x, r: abs(r * r - x) <= x)


def test_a_function_that_keeps_its_promise():
    assert broken(math.isqrt, FLOOR, NUMBERS) == []
    assert broken(math.isqrt, EXACT, NUMBERS) == []


def test_all_inputs_with_a_wrong_result_are_named():
    assert broken(lambda x: 2, FLOOR, NUMBERS) == [0, 1, 2, 3, 9]
    assert broken(lambda x: 2, EXACT, NUMBERS) == [0, 1, 9]


def test_nothing_is_promised_for_other_inputs():
    asked = []

    def picky(x):
        asked.append(x)
        return math.isqrt(x)

    # isqrt fails for negative numbers, and nobody has said that it must not.
    assert broken(picky, FLOOR, iter(NUMBERS)) == []
    assert asked == list(range(10))


def test_an_error_where_a_result_was_promised_breaks_it():
    assert broken(lambda x: 10 // x, (always, lambda x, r: True), [2, 0, 5]) == [0]
    assert broken(lambda x: None, FLOOR, [-1, 4]) == [4]


def test_a_promise_for_more_inputs_is_stronger():
    assert can_replace(FLOOR, EXACT, NUMBERS, RESULTS)
    assert not can_replace(EXACT, FLOOR, NUMBERS, RESULTS)
    assert compare(FLOOR, EXACT, NUMBERS, RESULTS) == "stronger"
    assert compare(EXACT, FLOOR, NUMBERS, RESULTS) == "weaker"


def test_a_promise_with_fewer_results_is_stronger():
    some = (always, lambda x, r: r > x)
    next_one = (always, lambda x, r: r == x + 1)
    assert compare(next_one, some, NUMBERS, RESULTS) == "stronger"
    assert compare(some, next_one, NUMBERS, RESULTS) == "weaker"


def test_more_inputs_but_looser_results_is_neither():
    exact_for_some = (lambda x: x > 0, lambda x, r: r == 2 * x)
    loose_for_all = (always, lambda x, r: r >= 2 * x)
    assert compare(exact_for_some, loose_for_all, [-1, 0, 1, 2], RESULTS) == "neither"
    assert compare(loose_for_all, exact_for_some, [-1, 0, 1, 2], RESULTS) == "neither"


def test_what_is_said_about_other_inputs_does_not_count():
    # The two differ only where the old one promises nothing.
    old = (lambda x: x >= 0, lambda x, r: r == x)
    new = (always, lambda x, r: r == abs(x))
    assert compare(new, old, NUMBERS, RESULTS) == "stronger"
    odd = (lambda x: x >= 0, lambda x, r: r == x if x >= 0 else r == 7)
    assert compare(old, odd, NUMBERS, RESULTS) == "equal"


def test_the_roots_among_each_other():
    assert compare(CLOSE, CLOSE, NUMBERS, RESULTS) == "equal"
    assert compare(FLOOR, CLOSE, NUMBERS, RESULTS) == "stronger"
    assert compare(EXACT, CLOSE, NUMBERS, RESULTS) == "neither"


def test_stronger_means_that_fewer_functions_keep_it():
    # All 27 functions from three inputs to three results, and which of them keep it.
    rng = random.Random(0)
    inputs, results = [0, 1, 2], ["a", "b", "c"]
    functions = [dict(zip(inputs, f)) for f in itertools.product(results, repeat=3)]
    seen = set()

    def random_spec():
        asked = {x for x in inputs if rng.random() < 0.7}
        fine = {x: rng.sample(results, rng.randint(1, 3)) for x in inputs}
        return (lambda x: x in asked), (lambda x, r: r in fine[x])

    for _ in range(300):
        a, b = random_spec(), random_spec()
        keep_a, keep_b = (
            {i for i, f in enumerate(functions) if not broken(f.get, spec, inputs)}
            for spec in (a, b)
        )
        want = (
            "equal"
            if keep_a == keep_b
            else "stronger"
            if keep_a < keep_b
            else "weaker"
            if keep_a > keep_b
            else "neither"
        )
        # A spec that allows every result is like one that does not ask for the input.
        full = [
            any(s[0](x) and all(s[1](x, r) for r in results) for x in inputs)
            for s in (a, b)
        ]
        if not any(full):
            assert compare(a, b, inputs, results) == want
            seen.add(want)
    assert seen == {"equal", "stronger", "weaker", "neither"}
