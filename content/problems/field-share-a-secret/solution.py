Point = tuple[int, int]


def shares(secret: int, coins: list[int], people: int, p: int) -> list[Point]:
    """The points (x, f(x)) for x = 1 … people, with f = secret + coins[0] x + …"""
    points = []
    for x in range(1, people + 1):
        y = 0
        for c in reversed([secret, *coins]):
            y = (y * x + c) % p
        points.append((x, y))
    return points


def through(points: list[Point], p: int) -> list[int]:
    """The coefficients of the polynomial through all points, the constant one first."""
    total = [0] * len(points)
    for x, y in points:
        part, below = [y], 1
        for other, _ in points:
            if other != x:
                # Multiply the part by (X - other).
                part = [low - other * c for low, c in zip([0, *part], [*part, 0])]
                below = below * (x - other) % p
        factor = pow(below, -1, p)
        total = [(t + factor * c) % p for t, c in zip(total, part)]
    return total


def alibi(points: list[Point], secret: int, p: int) -> list[int]:
    """Coins with which this secret leads to exactly these points."""
    return through([(0, secret), *points], p)[1:]
