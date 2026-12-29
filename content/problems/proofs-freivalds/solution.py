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
    A, B, C = A % p, B % p, C % p
    for _ in range(rounds):
        r = rng.integers(p, size=B.shape[1])
        if np.any((A @ (B @ r % p) - C @ r) % p):
            return False
    return True
