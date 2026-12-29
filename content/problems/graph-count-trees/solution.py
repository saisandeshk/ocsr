from fractions import Fraction

Edges = list[tuple[int, int]]


def _determinant(rows: list[list[int]]) -> int:
    """Elimination with fractions."""
    rows = [[Fraction(x) for x in row] for row in rows]
    result = Fraction(1)
    for k in range(len(rows)):
        pivot = next((i for i in range(k, len(rows)) if rows[i][k]), None)
        if pivot is None:
            return 0
        if pivot != k:
            rows[k], rows[pivot] = rows[pivot], rows[k]
            result = -result
        result *= rows[k][k]
        for i in range(k + 1, len(rows)):
            if rows[i][k]:
                factor = rows[i][k] / rows[k][k]
                rows[i] = [x - factor * y for x, y in zip(rows[i], rows[k])]
    return int(result)


def _minor(n: int, edges: Edges, without: set[int]) -> int:
    """The determinant of the Laplacian without the rows and columns of some nodes."""
    matrix = [[0] * n for _ in range(n)]
    for a, b in edges:
        matrix[a][a] += 1
        matrix[b][b] += 1
        matrix[a][b] -= 1
        matrix[b][a] -= 1
    keep = [i for i in range(n) if i not in without]
    return _determinant([[matrix[i][j] for j in keep] for i in keep])


def trees(n: int, edges: Edges) -> int:
    """The number of spanning trees of a graph."""
    return _minor(n, edges, {0})


def resistance(n: int, edges: Edges, a: int, b: int) -> Fraction:
    """The resistance between a and b, if each edge is a wire with the resistance 1."""
    return Fraction(_minor(n, edges, {a, b}), trees(n, edges))
