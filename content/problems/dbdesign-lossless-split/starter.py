from itertools import combinations

from _load import load_solution

closure = load_solution("dbdesign-closure-keys").closure

Rule = tuple[set[str], set[str]]


def is_lossless(columns: set[str], parts: list[set[str]], rules: list[Rule]) -> bool:
    """Whether joining the parts gives back every table that obeys the rules."""
    ...


def split(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """Cuts a table until every part is in Boyce-Codd normal form."""
    ...


# Ready to use:


def rejoin(rows: list[dict], parts: list[set[str]]) -> list[dict]:
    """Cuts the rows into the parts, without repetitions, and joins these again on the
    columns that they share."""
    joined = [{}]
    for part in parts:
        pieces = {tuple(sorted((c, row[c]) for c in part)) for row in rows}
        joined = [
            {**left, **dict(piece)}
            for left in joined
            for piece in sorted(pieces, key=str)
            if all(left.get(c, value) == value for c, value in piece)
        ]
    return joined
