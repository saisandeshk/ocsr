import math


def compound_scale(
    phi: float, alpha: float = 1.2, beta: float = 1.1, gamma: float = 1.15
) -> tuple[float, float, float]:
    """The factors for depth, width and resolution."""
    ...


def scale_network(
    stages: list[tuple[int, int, int]], side: int, phi: float
) -> tuple[list[tuple[int, int, int]], int]:
    """The enlarged stages (layers, channels, reduction),
    and the new side of the picture."""
    ...


def work(stages: list[tuple[int, int, int]], side: int) -> float:
    """The multiplications of all layers, each a 3 by 3 convolution that keeps
    the number of maps."""
    ...
