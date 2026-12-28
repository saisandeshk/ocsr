import numpy as np


def shares(sizes: np.ndarray, temperature: float) -> np.ndarray:
    """The share of each source, (S,), in proportion to its size to the power
    of 1 / temperature."""
    weights = np.asarray(sizes, dtype=float) ** (1 / temperature)
    return weights / weights.sum()


def plan(
    sizes: np.ndarray, temperature: float, total: float, most: float
) -> np.ndarray:
    """How many tokens to take from each source, (S,).

    None is read more than `most` times.
    """
    limits = most * np.asarray(sizes, dtype=float)
    if limits.sum() < total * (1 - 1e-12):
        raise ValueError(
            f"the sources give {limits.sum():.3g} tokens at most, not {total:.3g}"
        )
    tokens, free = np.zeros(len(limits)), np.ones(len(limits), dtype=bool)
    while free.any():
        tokens[free] = (total - tokens[~free].sum()) * shares(sizes[free], temperature)
        over = free & (tokens > limits)
        if not over.any():
            break
        tokens[over] = limits[over]
        free &= ~over
    return tokens
