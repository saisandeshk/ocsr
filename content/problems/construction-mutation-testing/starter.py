from collections.abc import Callable


def mutants(source: str) -> list[tuple[int, str]]:
    """All programs that differ from this one by one small mistake,
    each with the number of the line that was changed."""
    ...


def survivors(source: str, check: Callable[[dict], None]) -> list[tuple[int, str]]:
    """The mutants that a test does not notice. A ValueError if the test does not
    even accept the program itself."""
    ...


def check_shipping(names: dict) -> None:
    """A test of the function shipping that no mutant survives."""
    ...


# Ready to use:

SWAP = {
    **{"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="},
    **{"+": "-", "-": "+", "and": "or", "or": "and"},
}

SHIPPING = """\
def shipping(total, member):
    if total >= 50 or (member and total >= 20):
        return 0
    return 5
"""
