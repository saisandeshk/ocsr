def function_faults(pairs: list[tuple], domain: set) -> tuple[set, set]:
    """The elements of the domain that have no output,
    and those that have several different ones."""
    outputs = {x: set() for x in domain}
    for x, y in pairs:
        if x in outputs:
            outputs[x].add(y)
    missing = {x for x, ys in outputs.items() if not ys}
    ambiguous = {x for x, ys in outputs.items() if len(ys) > 1}
    return missing, ambiguous


def undo(table: dict) -> dict:
    """The dict from each output back to its input.

    A ValueError if two inputs share an output.
    """
    back = {y: x for x, y in table.items()}
    if len(back) < len(table):
        raise ValueError("two inputs share an output")
    return back
