import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
message, verify = mod.message, mod.verify

P = 2**61 - 1


def g(x):
    """Degree 2 in the first variable, 1 in the others."""
    a, b, c = x
    return (a * a * b + 3 * c + a * c + 5) % P


def total(f, n):
    return sum(f(x) for x in itertools.product([0, 1], repeat=n))


def honest(f, n, degree, p=P):
    """The prover, written once more: a sum over the variables that are still open."""

    def values(fixed):
        after = n - len(fixed) - 1
        return [
            sum(f([*fixed, x, *b]) for b in itertools.product([0, 1], repeat=after)) % p
            for x in range(degree + 1)
        ]

    return values


class Fixed:
    """A generator that gives numbers from a list, and counts."""

    def __init__(self, *numbers):
        self.numbers = list(numbers)

    def randrange(self, p):
        return self.numbers.pop(0)


def test_the_first_message_by_hand():
    # g(X, b, c) over b, c: 2 X² + 3 · 2 + 2 X + 4 · 5
    assert message(g, 3, [], 2, P) == [26, 30, 38]


def test_a_message_with_fixed_numbers():
    # a = 2: 4 X + 3 c + 2 c + 5 over c, then with b = 7: 28 + 5 X + 5
    assert message(g, 3, [2], 2, P) == [15, 23, 31]
    assert message(g, 3, [2, 7], 1, P) == [33, 38]


def test_a_message_is_taken_modulo_p():
    assert message(lambda x: 10 * x[0] + 9 * x[1], 2, [], 1, 13) == [9, 3]


def test_an_honest_prover_with_a_true_claim_passes():
    for seed in range(20):
        assert verify(total(g, 3), g, 3, 2, P, honest(g, 3, 2), random.Random(seed))


def test_an_honest_prover_cannot_defend_a_wrong_number():
    for wrong in (-1, 1, 1000):
        claim = total(g, 3) + wrong
        assert not verify(claim, g, 3, 2, P, honest(g, 3, 2), random.Random(0))


def test_a_lie_in_the_first_message_shows_up_later():
    right = honest(g, 3, 2)

    def bent(fixed):
        values = right(fixed)
        return values if fixed else [values[0] + 1, *values[1:]]

    assert not verify(total(g, 3) + 1, g, 3, 2, P, bent, random.Random(1))


def test_a_prover_that_lies_to_the_end_fails_at_the_last_look():
    # It invents every message: each adds up to what the verifier expects.
    def value(line, x):
        return (line[0] + (line[1] - line[0]) * x) % P

    def liar(fixed):
        claim = 1234
        for r in fixed:
            claim = value([claim, 0], r)
        return [claim, 0]

    f = lambda x: (x[0] + 2 * x[1] * x[2]) % P
    assert not verify(1234, f, 3, 1, P, liar, random.Random(2))


def test_a_lie_passes_if_the_random_point_is_its_root():
    # The sum of X over 0 and 1 is 1. The claim is 3, defended with 2 - X, which
    # agrees with X at the point 1 and nowhere else.
    f, liar = lambda x: x[0], lambda fixed: [2, 1]
    assert verify(3, f, 1, 1, 101, liar, Fixed(1))
    assert not any(verify(3, f, 1, 1, 101, liar, Fixed(r)) for r in range(2, 101))


def test_a_message_of_another_length_is_refused():
    f = lambda x: (x[0] + x[1]) % P
    for degree in (0, 2, 5):  # right values, but too few or too many
        assert not verify(4, f, 2, 1, P, honest(f, 2, degree), random.Random(3))


def test_the_verifier_looks_at_g_only_once():
    seen, right = [], honest(g, 3, 2)

    def watched(x):
        seen.append(list(x))
        return g(x)

    assert verify(total(g, 3), watched, 3, 2, P, right, Fixed(11, 22, 33))
    assert seen == [[11, 22, 33]]
    assert not verify(total(g, 3) + 1, watched, 3, 2, P, right, Fixed(11, 22, 33))
    assert len(seen) == 1


def test_a_prover_can_do_what_it_wants_with_its_list():
    right = honest(g, 3, 2)

    def careless(fixed):
        values = right(fixed)
        fixed.clear()
        return [v - P for v in values]  # the same numbers modulo p

    assert verify(total(g, 3) + P, g, 3, 2, P, careless, random.Random(4))


def test_what_g_returns_is_meant_modulo_p_too():
    f = lambda x: 5 * x[0] * x[0] + 4 * x[1] - 30
    # f(7, 9) is 251, and that is 4 modulo 13.
    claim, prover = total(f, 2), honest(f, 2, 2, 13)
    assert verify(claim, f, 2, 2, 13, prover, Fixed(7, 9))
    assert not verify(claim + 1, f, 2, 2, 13, prover, Fixed(7, 9))


def test_the_solutions_of_a_formula_are_counted():
    # (1 or 2) and (not 1 or 3) and (not 2 or not 3 or 4), written as a polynomial.
    def f(x):
        a, b, c, d = x
        return (1 - (1 - a) * (1 - b)) * (1 - a * (1 - c)) * (1 - b * c * (1 - d)) % P

    count = sum(
        bool((a or b) and (not a or c) and (not b or not c or d))
        for a, b, c, d in itertools.product([0, 1], repeat=4)
    )
    prover = lambda fixed: message(f, 4, fixed, 2, P)
    assert verify(count, f, 4, 2, P, prover, random.Random(5))
    assert not verify(count + 1, f, 4, 2, P, prover, random.Random(5))
