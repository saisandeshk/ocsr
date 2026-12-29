import random
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
first_fault, proves = mod.first_fault, mod.proves

P, Q, R = "p", "q", "r"


def true(f, row):
    if isinstance(f, str):
        return row[f]
    parts = [true(x, row) for x in f[1:]]
    return {
        "not": lambda a: not a,
        "and": lambda a, b: a and b,
        "or": lambda a, b: a or b,
        "if": lambda a, b: b or not a,
    }[f[0]](*parts)


def follows(given, claim):
    """Whether the claim is true in every row of the truth table
    in which the given is."""
    rows = (dict(zip("pqr", v)) for v in product((True, False), repeat=3))
    return all(true(claim, row) for row in rows if all(true(g, row) for g in given))


def last_is_right(given, claim, reason, *numbers):
    """Judges one line behind the given ones."""
    proof = [(g, "given") for g in given] + [(claim, reason, *numbers)]
    fault = first_fault(given, proof)
    assert fault in (None, len(given))
    return fault is None


def test_only_what_is_given_may_be_taken_as_given():
    assert first_fault([P], [(P, "given")]) is None
    assert first_fault([P], [(P, "given"), (Q, "given")]) == 1
    assert first_fault([], []) is None and not proves([P], [], P)


def test_and_is_put_together_and_taken_apart():
    assert last_is_right([P, Q], ("and", P, Q), "both", 0, 1)
    assert not last_is_right([P, Q], ("and", Q, P), "both", 0, 1)
    assert last_is_right([P, Q], ("and", P, P), "both", 0, 0)
    both = ("and", P, ("not", Q))
    assert last_is_right([both], P, "part", 0)
    assert last_is_right([both], ("not", Q), "part", 0)
    assert not last_is_right([both], Q, "part", 0)


def test_or_needs_one_of_its_parts():
    assert last_is_right([P], ("or", P, Q), "either", 0)
    assert last_is_right([P], ("or", Q, P), "either", 0)
    assert not last_is_right([P], ("or", Q, R), "either", 0)
    assert not last_is_right([("or", P, Q)], P, "part", 0)


def test_an_if_is_applied_in_its_direction_only():
    rule = ("if", P, Q)
    assert last_is_right([rule, P], Q, "apply", 0, 1)
    assert not last_is_right([rule, Q], P, "apply", 0, 1)
    assert not last_is_right([rule, P], Q, "apply", 1, 0)
    assert not last_is_right([rule, P], R, "apply", 0, 1)


def test_an_if_is_denied_from_its_end_only():
    rule = ("if", P, Q)
    assert last_is_right([rule, ("not", Q)], ("not", P), "deny", 0, 1)
    assert not last_is_right([rule, ("not", P)], ("not", Q), "deny", 0, 1)


def test_a_chain_needs_the_same_link_in_the_middle():
    a, b = ("if", P, Q), ("if", Q, R)
    assert last_is_right([a, b], ("if", P, R), "chain", 0, 1)
    assert not last_is_right([a, b], ("if", P, R), "chain", 1, 0)
    assert not last_is_right([a, a], ("if", P, Q), "chain", 0, 1)


def test_all_cases_must_lead_to_the_claim():
    either, a, b = ("or", P, Q), ("if", P, R), ("if", Q, R)
    assert last_is_right([either, a, b], R, "cases", 0, 1, 2)
    assert not last_is_right([either, a, b], R, "cases", 0, 1, 1)
    assert not last_is_right([either, a, b], R, "cases", 0, 2, 1)
    assert not last_is_right([either, a, ("if", Q, P)], R, "cases", 0, 1, 2)


def test_nobody_may_refer_to_himself_or_to_what_comes_later():
    both = ("and", P, P)
    assert first_fault([], [(P, "part", 1), (both, "both", 0, 0)]) == 0
    assert first_fault([], [(both, "both", 0, 0)]) == 0
    # The last line, seen from the front with a negative number.
    assert first_fault([Q], [(Q, "given"), (P, "part", -1), (both, "both", 1, 1)]) == 1


def test_unknown_reasons_and_wrong_numbers_are_faults():
    assert not last_is_right([P], P, "trust me", 0)
    assert not last_is_right([P], P, "given", 0)
    assert not last_is_right([("if", P, Q), P], Q, "apply", 0)
    assert not last_is_right([("and", P, Q)], P, "part", 0, 0)
    assert not last_is_right([P, Q], ("and", P, Q), "both", 0)


def test_the_first_of_several_faults_is_reported():
    given = [("if", P, Q), P]
    proof = [(given[0], "given"), (P, "given"), (R, "apply", 0, 1), (Q, "apply", 1, 0)]
    assert first_fault(given, proof) == 2
    assert not proves(given, proof, Q)
    good = proof[:2] + [(Q, "apply", 0, 1)]
    assert proves(given, good, Q) and not proves(given, good, P)


def test_whatever_is_accepted_is_true():
    # Random lines: most are nonsense, and each one that passes has to follow.
    rng = random.Random(0)
    small = [P, Q, R, ("not", P), ("not", Q)]
    forms = small + [
        (w, a, b) for w in ("and", "or", "if") for a in small for b in small
    ]
    reasons = {
        "both": 2,
        "part": 1,
        "either": 1,
        "apply": 2,
        "deny": 2,
        "chain": 2,
        "cases": 3,
    }
    passed = set()
    for _ in range(4000):
        given = [rng.choice(small)] + [
            (rng.choice(["and", "or", "if", "if"]), *rng.choices(small[:4], k=2))
            for _ in range(3)
        ]
        proof = [(g, "given") for g in given]
        for reason, many in reasons.items():
            claim = rng.choice(small if reason in ("part", "apply", "cases") else forms)
            line = (claim, reason, *rng.choices(range(4), k=many))
            if first_fault(given, proof + [line]) is None:
                passed.add(reason)
                assert follows(given, claim), (given, line)
    assert len(passed) >= 6
