import itertools
from collections.abc import Iterable

Clause = tuple[int, ...]


def to_graph(clauses: list[Clause]) -> tuple[int, set[tuple[int, int]]]:
    """(number of points, edges (i, j) with i < j): a point for each literal, connected
    to those of its clause and to its opposites."""
    points = [(c, literal) for c, clause in enumerate(clauses) for literal in clause]
    edges = {
        (i, j)
        for (i, (c, a)), (j, (d, b)) in itertools.combinations(enumerate(points), 2)
        if c == d or a == -b
    }
    return len(points), edges


def to_assignment(clauses: list[Clause], chosen: Iterable[int]) -> dict[int, bool]:
    """Variable → value, so that the literals at the chosen points are true."""
    points = [literal for clause in clauses for literal in clause]
    values = {abs(literal): False for literal in points}
    for i in chosen:
        values[abs(points[i])] = points[i] > 0
    return values


# Ready to use:


def largest_independent_set(n: int, edges: set[tuple[int, int]]) -> set[int]:
    """As many of the points 0 … n - 1 as possible, no two of them connected.

    It tries both ways for a point, so its time can double with each one.
    """
    near = {i: set() for i in range(n)}
    for i, j in edges:
        near[i].add(j)
        near[j].add(i)

    def best(left: set[int]) -> set[int]:
        if not left:
            return set()
        i = min(left, key=lambda i: (len(near[i] & left), i))
        if len(near[i] & left) <= 1:  # nothing is lost by taking it
            return {i} | best(left - near[i] - {i})
        i = max(left, key=lambda i: (len(near[i] & left), -i))
        with_it = {i} | best(left - near[i] - {i})
        return max(with_it, best(left - {i}), key=len)

    return best(set(range(n)))
