from fractions import Fraction
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
same_difference, same_ratio = mod.same_difference, mod.same_ratio
classes, two_answers = mod.classes, mod.two_answers

NATURAL = list(product(range(5), repeat=2))
RATIOS = [(a, b) for a in range(-2, 3) for b in (-2, -1, 1, 2, 3, 4)]


class Counting(int):
    """A natural number that refuses to be subtracted or divided."""

    def no(self, other):
        raise AssertionError("only sums and products are allowed here")

    __sub__ = __rsub__ = __truediv__ = __floordiv__ = __mod__ = __rtruediv__ = no


def is_proof(found, operation, same):
    p, q, r, s = found
    return same(p, r) and same(q, s) and not same(operation(p, q), operation(r, s))


def test_pairs_with_the_same_difference():
    for p in NATURAL:
        for q in NATURAL:
            assert same_difference(p, q) == (p[0] - p[1] == q[0] - q[1])


def test_pairs_with_the_same_ratio():
    for p in RATIOS:
        for q in RATIOS:
            assert same_ratio(p, q) == (Fraction(*p) == Fraction(*q)), (p, q)


def test_nothing_is_subtracted_or_divided():
    p, q = (Counting(2), Counting(5)), (Counting(4), Counting(7))
    assert same_difference(p, q) and not same_ratio(p, q)


def test_groups_keep_the_order_of_the_list():
    pairs = [(1, 2), (1, 3), (2, 4), (0, 5), (2, 6), (1, 2), (0, 1)]
    before = list(pairs)
    assert classes(pairs, same_ratio) == [
        [(1, 2), (2, 4), (1, 2)], [(1, 3), (2, 6)], [(0, 5), (0, 1)]]
    assert pairs == before and classes([], same_ratio) == []


def test_differences_from_minus_four_to_four():
    groups = classes(NATURAL, same_difference)
    assert len(groups) == 9 and sum(map(len, groups)) == 25
    assert all(len({a - b for a, b in group}) == 1 for group in groups)


def test_the_usual_arithmetic_is_well_defined():
    pairs = NATURAL[:16]
    plus = lambda p, q: (p[0] + q[0], p[1] + q[1])
    times = lambda p, q: (p[0] * q[0] + p[1] * q[1], p[0] * q[1] + p[1] * q[0])
    minus = lambda p, q: (p[0] + q[1], p[1] + q[0])
    for operation in (plus, times, minus):
        assert two_answers(operation, same_difference, pairs) is None
    ratios = RATIOS[:20]
    add = lambda p, q: (p[0] * q[1] + q[0] * p[1], p[1] * q[1])
    multiply = lambda p, q: (p[0] * q[0], p[1] * q[1])
    assert two_answers(add, same_ratio, ratios) is None
    assert two_answers(multiply, same_ratio, ratios) is None


def test_tops_and_bottoms_together_has_two_answers():
    rule = lambda p, q: (p[0] + q[0], p[1] + q[1])
    pairs = [(1, 2), (1, 3), (2, 4)]
    assert is_proof(two_answers(rule, same_ratio, pairs), rule, same_ratio)


def test_multiplying_the_parts_of_differences_has_two_answers():
    rule = lambda p, q: (p[0] * q[0], p[1] * q[1])
    found = two_answers(rule, same_difference, NATURAL[:12])
    assert is_proof(found, rule, same_difference)


def test_a_rule_may_fail_on_one_side_only():
    # The first pair may be written in any way, and the second one may not.
    rule = lambda p, q: (p[0] * q[1], p[1])
    pairs = [(1, 2), (2, 4), (3, 5)]
    assert is_proof(two_answers(rule, same_ratio, pairs), rule, same_ratio)
    left = lambda p, q: rule(q, p)
    assert is_proof(two_answers(left, same_ratio, pairs), left, same_ratio)


def test_too_few_examples_show_nothing():
    rule = lambda p, q: (p[0] + q[0], p[1] + q[1])
    assert two_answers(rule, same_ratio, [(1, 2), (1, 3), (3, 4)]) is None
    assert two_answers(rule, same_ratio, []) is None
