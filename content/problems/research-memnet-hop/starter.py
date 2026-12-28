import numpy as np


def hop(
    u: np.ndarray, keys: np.ndarray, values: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The state (d,) after one look at the memory,
    and the weight of each sentence, (n,). keys, values: (n, d)."""
    ...


def run_hops(
    u: np.ndarray, memory: list[tuple[np.ndarray, np.ndarray]]
) -> tuple[np.ndarray, np.ndarray]:
    """The state (d,) after all hops, and the weights of each, (hops, n).

    memory: (keys, values) for each hop.
    """
    ...
