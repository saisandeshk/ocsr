Statement = tuple[str, str, str]


def points_to(program: list[Statement]) -> dict[str, set[str]]:
    """For each variable of the program, the variables whose address it may hold."""
    targets = {name: set() for _, p, q in program for name in (p, q)}
    changed = True
    while changed:
        changed = False
        for kind, p, q in program:
            into = set(targets[p]) if kind == "store" else {p}
            if kind == "address":
                new = {q}
            elif kind == "load":
                new = set().union(*(targets[x] for x in targets[q]))
            else:
                new = set(targets[q])
            for name in into:
                if not new <= targets[name]:
                    targets[name] |= new
                    changed = True
    return targets


def may_change(program: list[Statement], x: str) -> list[int]:
    """The numbers of the statements that may give the variable x a new value,
    in rising order."""
    targets = points_to(program)
    return [
        i
        for i, (kind, p, _) in enumerate(program)
        if (x in targets[p] if kind == "store" else p == x)
    ]
