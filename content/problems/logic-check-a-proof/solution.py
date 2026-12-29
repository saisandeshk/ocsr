Formula = str | tuple
Line = tuple


def first_fault(given: list[Formula], proof: list[Line]) -> int | None:
    """The position of the first line that does not follow, or None if all do."""
    for at, (claim, reason, *numbers) in enumerate(proof):
        if not all(0 <= i < at for i in numbers):
            return at
        if not _follows(claim, reason, [proof[i][0] for i in numbers], given):
            return at
    return None


def _follows(
    claim: Formula, reason: str, lines: list[Formula], given: list[Formula]
) -> bool:
    match reason, lines, claim:
        case "given", [], _:
            return claim in given
        case "both", [a, b], ("and", c, d):
            return (a, b) == (c, d)
        case "part", [("and", a, b)], _:
            return claim in (a, b)
        case "either", [a], ("or", b, c):
            return a in (b, c)
        case "apply", [("if", a, b), c], _:
            return (a, b) == (c, claim)
        case "deny", [("if", a, b), ("not", c)], ("not", d):
            return (a, b) == (d, c)
        case "chain", [("if", a, b), ("if", c, d)], ("if", e, f):
            return b == c and (a, d) == (e, f)
        case "cases", [("or", a, b), ("if", c, d), ("if", e, f)], _:
            return (a, b) == (c, e) and d == f == claim
    return False


def proves(given: list[Formula], proof: list[Line], claim: Formula) -> bool:
    """Whether the proof is without fault and ends with the claim."""
    return bool(proof) and proof[-1][0] == claim and first_fault(given, proof) is None
