import io
import tokenize
from collections.abc import Callable


def mutants(source: str) -> list[tuple[int, str]]:
    """All programs that differ from this one by one small mistake,
    each with the number of the line that was changed."""
    lines = source.splitlines(keepends=True)
    found = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NUMBER and token.string.isdigit():
            new = str(int(token.string) + 1)
        elif token.string in SWAP:
            new = SWAP[token.string]
        else:
            continue
        (row, start), (_, end) = token.start, token.end
        line = lines[row - 1]
        changed = line[:start] + new + line[end:]
        found.append((row, "".join([*lines[: row - 1], changed, *lines[row:]])))
    return found


def survivors(source: str, check: Callable[[dict], None]) -> list[tuple[int, str]]:
    """The mutants that a test does not notice. A ValueError if the test does not
    even accept the program itself."""

    def passes(program: str) -> bool:
        names = {}
        try:
            exec(program, names)
            check(names)
        except Exception:
            return False
        return True

    if not passes(source):
        raise ValueError("the test fails for the program as it is")
    return [mutant for mutant in mutants(source) if passes(mutant[1])]


def check_shipping(names: dict) -> None:
    """A test of the function shipping that no mutant survives."""
    shipping = names["shipping"]
    assert shipping(50, False) == 0
    assert shipping(49, False) == 5
    assert shipping(20, True) == 0
    assert shipping(19, True) == 5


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
