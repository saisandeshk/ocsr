Clause = tuple[int, ...]


def propagate(
    clauses: list[Clause], known: dict[int, bool]
) -> tuple[list[Clause], dict[int, bool]] | None:
    """Draws all conclusions from clauses with a single open literal. Returns what is
    left of the clauses, and all values that are known then. None at a contradiction."""
    known = dict(known)
    while True:
        left, alone = [], None
        for clause in clauses:
            if any(known.get(abs(x)) == (x > 0) for x in clause):
                continue
            rest = tuple(x for x in clause if abs(x) not in known)
            if not rest:
                return None
            if len(rest) == 1:
                known[abs(rest[0])] = rest[0] > 0
                alone = rest
            else:
                left.append(rest)
        if alone is None:
            return left, known
        clauses = left


def solve(
    clauses: list[Clause], known: dict[int, bool] | None = None
) -> dict[int, bool] | None:
    """Values with which every clause is true, or None if there are none."""
    state = propagate(clauses, known or {})
    if state is None:
        return None
    left, known = state
    if not left:
        return known
    x = min(left, key=len)[0]
    for guess in (x > 0, x < 0):
        found = solve(left, {**known, abs(x): guess})
        if found is not None:
            return found
    return None


def follows(clauses: list[Clause], claim: Clause) -> bool:
    """Whether the claim is true for all values with which every clause is true."""
    return solve([*clauses, *((-x,) for x in claim)]) is None
