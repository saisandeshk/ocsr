from itertools import product

Table = list[list[int]]


def _neutral(s: Table) -> int:
    return next(e for e in range(len(s)) if s[e][e] == e)


def _order(s: Table, a: int) -> int:
    power, count = a, 1
    while power != _neutral(s):
        power, count = s[power][a], count + 1
    return count


def _extend(s: Table, t: Table, names: dict[int, int]) -> dict[int, int] | None:
    """All names that follow from those of some generators, or None if they clash."""
    f = {_neutral(s): _neutral(t)}
    todo = list(f)
    for x in todo:
        for g, h in names.items():
            y, name = s[x][g], t[f[x]][h]
            if y not in f:
                f[y] = name
                todo.append(y)
            elif f[y] != name:
                return None
    return f


def generators(s: Table) -> list[int]:
    """Elements from which all others can be made, found in order."""
    chosen = []
    for a in range(len(s)):
        if a not in _extend(s, s, {g: g for g in chosen}):
            chosen.append(a)
    return chosen


def renaming(s: Table, t: Table) -> list[int] | None:
    """A list f with f[s[a][b]] == t[f[a]][f[b]], each element used once, or None."""
    n, chosen = len(s), generators(s)
    if n != len(t):
        return None
    orders = [_order(t, a) for a in range(n)]
    choices = [[b for b in range(n) if orders[b] == _order(s, g)] for g in chosen]
    for images in product(*choices):
        f = _extend(s, t, dict(zip(chosen, images)))
        if f and len(set(f.values())) == n:
            return [f[a] for a in range(n)]
    return None
