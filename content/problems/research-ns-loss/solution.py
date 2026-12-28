import numpy as np


def ns_step(
    v: np.ndarray, u: np.ndarray, U_neg: np.ndarray, rate: float
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
    """The loss before the step, and the new vectors v, (D,), u, (D,),
    and U_neg, (k, D)."""
    U = np.vstack([u, U_neg])
    real = np.arange(len(U)) == 0
    z = U @ v
    loss = np.logaddexp(0, np.where(real, -z, z)).sum()
    wrong = np.exp(-np.logaddexp(0, -z)) - real
    new_U = U - rate * wrong[:, None] * v
    return float(loss), v - rate * wrong @ U, new_U[0], new_U[1:]
