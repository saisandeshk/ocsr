import numpy as np

from _load import load_solution

unbroadcast = load_solution("dl-core-backward-addition").unbroadcast


def matmul_backward(
    grad_output: np.ndarray, a: np.ndarray, b: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients (grad_a, grad_b) of c = a @ b, in the shapes of a and b.

    a: (..., m, k). b: (..., k, n). grad_output: (..., m, n).
    """
    ...
