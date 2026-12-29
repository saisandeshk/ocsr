Triangle = tuple[int, int, int]


def euler(triangles: list[Triangle]) -> int:
    """Corners minus edges plus triangles."""
    ...


def is_closed(triangles: list[Triangle]) -> bool:
    """Whether two triangles meet at each edge, and a single ring at each corner."""
    ...


def kind(triangles: list[Triangle]) -> tuple[str, int]:
    """("handles", g) for a surface with two sides, ("crosscaps", c) for one side."""
    ...
