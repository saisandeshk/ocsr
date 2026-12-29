import numpy as np


def check_product(
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    p: int,
    rounds: int,
    rng: np.random.Generator,
) -> bool:
    """Whether C passes as the product of A and B modulo a prime p, in all rounds.

    A: (n, m), B: (m, k), C: (n, k), all int64.
    """
    ...
