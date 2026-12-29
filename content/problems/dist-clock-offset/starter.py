def offset(
    sent: float, received: float, answered: float, arrived: float
) -> tuple[float, float]:
    """How far the own clock is behind the other one, and the largest possible error."""
    ...


def best(samples: list[tuple[float, float, float, float]]) -> tuple[float, float]:
    """The result with the smallest error of several questions to one server."""
    ...


def agree(answers: list[tuple[float, float]]) -> tuple[float, float, int]:
    """The interval that lies in as many of the ranges as possible, and their number."""
    ...
