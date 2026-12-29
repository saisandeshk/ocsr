from collections import defaultdict
from itertools import combinations

Triangle = tuple[int, int, int]


def _edges(triangles: list[Triangle]) -> dict[frozenset[int], list[Triangle]]:
    """The triangles at each edge."""
    at = defaultdict(list)
    for t in triangles:
        for pair in combinations(t, 2):
            at[frozenset(pair)].append(t)
    return at


def euler(triangles: list[Triangle]) -> int:
    """Corners minus edges plus triangles."""
    corners = {c for t in triangles for c in t}
    return len(corners) - len(_edges(triangles)) + len(triangles)


def is_closed(triangles: list[Triangle]) -> bool:
    """Whether two triangles meet at each edge, and a single ring at each corner."""
    if any(len(two) != 2 for two in _edges(triangles).values()):
        return False
    around = defaultdict(lambda: defaultdict(list))
    for t in triangles:
        for c in t:
            a, b = [x for x in t if x != c]
            around[c][a].append(b)
            around[c][b].append(a)
    for ring in around.values():
        # Every place of the ring has two neighbors. Is all of it reached from one?
        todo = [next(iter(ring))]
        seen = set(todo)
        for x in todo:
            new = set(ring[x]) - seen
            seen |= new
            todo += new
        if len(seen) < len(ring):
            return False
    return True


def _runs(t: Triangle) -> list[tuple[int, int]]:
    a, b, c = t
    return [(a, b), (b, c), (c, a)]


def kind(triangles: list[Triangle]) -> tuple[str, int]:
    """("handles", g) for a surface with two sides, ("crosscaps", c) for one side."""
    at, chi = _edges(triangles), euler(triangles)
    turned = {frozenset(triangles[0]): triangles[0]}
    todo = [triangles[0]]
    for t in todo:
        for a, b in _runs(t):
            for other in at[frozenset((a, b))]:
                name = frozenset(other)
                if name == frozenset(t):
                    continue
                (c,) = name - {a, b}
                if name not in turned:
                    turned[name] = (b, a, c)
                    todo.append((b, a, c))
                elif (b, a) not in _runs(turned[name]):
                    return "crosscaps", 2 - chi
    return "handles", (2 - chi) // 2
