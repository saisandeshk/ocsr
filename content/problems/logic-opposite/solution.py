Formula = tuple

OPPOSITE = {"and": "or", "or": "and", "all": "some", "some": "all"}


def holds(formula: Formula, things: list, facts: dict[str, set[tuple]]) -> bool:
    """Whether the formula is true in a world with these things and facts."""

    def true(f, who):
        kind, *parts = f
        if kind == "not":
            return not true(parts[0], who)
        if kind in ("and", "or", "if"):
            a, b = true(parts[0], who), true(parts[1], who)
            return {"and": a and b, "or": a or b, "if": not a or b}[kind]
        if kind in ("all", "some"):
            x, body = parts
            cases = (true(body, {**who, x: thing}) for thing in things)
            return all(cases) if kind == "all" else any(cases)
        return tuple(who[x] for x in parts) in facts[kind]

    return true(formula, {})


def negate(formula: Formula) -> Formula:
    """The opposite of the formula, with "not" only directly before facts."""
    return _push(formula, True)


def _push(f: Formula, deny: bool) -> Formula:
    """The formula or its opposite, with every "not" moved to the facts."""
    kind, *parts = f
    if kind == "not":
        return _push(parts[0], not deny)
    if kind == "if":
        a, b = _push(parts[0], not deny), _push(parts[1], deny)
        return ("and" if deny else "or", a, b)
    if kind in ("and", "or"):
        word = OPPOSITE[kind] if deny else kind
        return (word, _push(parts[0], deny), _push(parts[1], deny))
    if kind in ("all", "some"):
        return (OPPOSITE[kind] if deny else kind, parts[0], _push(parts[1], deny))
    return ("not", f) if deny else f
