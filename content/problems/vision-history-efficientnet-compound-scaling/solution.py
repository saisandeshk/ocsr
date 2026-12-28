import math


def compound_scale(
    phi: float, alpha: float = 1.2, beta: float = 1.1, gamma: float = 1.15
) -> tuple[float, float, float]:
    """The factors for depth, width and resolution."""
    return alpha**phi, beta**phi, gamma**phi


def scale_network(
    stages: list[tuple[int, int, int]], side: int, phi: float
) -> tuple[list[tuple[int, int, int]], int]:
    """The enlarged stages (layers, channels, reduction),
    and the new side of the picture."""
    d, w, r = compound_scale(phi)
    larger = [
        (math.ceil(d * n), max(8, int(w * c / 8 + 0.5) * 8), reduction)
        for n, c, reduction in stages
    ]
    return larger, round(r * side)


def work(stages: list[tuple[int, int, int]], side: int) -> float:
    """The multiplications of all layers, each a 3 by 3 convolution that keeps
    the number of maps."""
    return float(
        sum(n * 9 * c**2 * (side / reduction) ** 2 for n, c, reduction in stages)
    )
