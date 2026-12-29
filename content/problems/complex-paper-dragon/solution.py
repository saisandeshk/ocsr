def turns(n: int) -> str:
    """The turns L and R along a strip that was folded n times and opened."""
    if n == 0:
        return ""
    half = turns(n - 1)
    return half + "L" + half[::-1].translate(str.maketrans("LR", "RL"))


def path(n: int) -> list[complex]:
    """The corners of the opened strip, from 0, with 1 as the first step."""
    step = 1
    points = [0, 1]
    for turn in turns(n):
        step *= 1j if turn == "L" else -1j
        points.append(points[-1] + step)
    return points


def end(n: int) -> tuple[int, int]:
    """The coordinates of the last corner, found without the path."""
    x, y = 1, 0
    for _ in range(n):
        x, y = x - y, x + y
    return x, y
