def function_faults(pairs: list[tuple], domain: set) -> tuple[set, set]:
    """The elements of the domain that have no output,
    and those that have several different ones."""
    ...


def undo(table: dict) -> dict:
    """The dict from each output back to its input.

    A ValueError if two inputs share an output.
    """
    ...
