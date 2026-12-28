def fold(sizes: list[int], low: int, summary: int) -> int:
    """How many of the oldest messages a summary has to replace,
    so that at most `low` tokens are left."""
    ...


def cost(sizes: list[int], high: int, low: int, summary: int) -> tuple[float, int]:
    """What reading a whole talk costs, and how often it was folded."""
    ...
