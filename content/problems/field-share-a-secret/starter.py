Point = tuple[int, int]


def shares(secret: int, coins: list[int], people: int, p: int) -> list[Point]:
    """The points (x, f(x)) for x = 1 … people, with f = secret + coins[0] x + …"""
    ...


def through(points: list[Point], p: int) -> list[int]:
    """The coefficients of the polynomial through all points, the constant one first."""
    ...


def alibi(points: list[Point], secret: int, p: int) -> list[int]:
    """Coins with which this secret leads to exactly these points."""
    ...
