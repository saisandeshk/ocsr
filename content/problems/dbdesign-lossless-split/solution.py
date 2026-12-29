from itertools import combinations

from _load import load_solution

closure = load_solution("dbdesign-closure-keys").closure

Rule = tuple[set[str], set[str]]


def is_lossless(columns: set[str], parts: list[set[str]], rules: list[Rule]) -> bool:
    """Whether joining the parts gives back every table that obeys the rules."""
    grid = [
        {c: 0 if c in part else i for c in columns} for i, part in enumerate(parts, 1)
    ]
    changed = True
    while changed:
        changed = False
        for left, right in rules:
            for a, b in combinations(grid, 2):
                if any(a[c] != b[c] for c in left):
                    continue
                for c in right:
                    if a[c] != b[c]:
                        small, large = sorted((a[c], b[c]))
                        for row in grid:
                            row[c] = small if row[c] == large else row[c]
                        changed = True
    return any(not any(row.values()) for row in grid)


def split(columns: set[str], rules: list[Rule]) -> list[set[str]]:
    """Cuts a table until every part is in Boyce-Codd normal form."""
    for size in range(1, len(columns)):
        for left in map(set, combinations(sorted(columns), size)):
            reach = closure(left, rules) & columns
            if left < reach < columns:
                rest = left | (columns - reach)
                return split(reach, rules) + split(rest, rules)
    return [set(columns)]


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
