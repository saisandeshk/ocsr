import numpy as np

from _load import load_solution

linear_forward = load_solution("dl-training-linear-forward").linear_forward


def lora_forward(
    x: np.ndarray,
    base_weight: np.ndarray,
    base_bias: np.ndarray,
    lora_A: np.ndarray,
    lora_B: np.ndarray,
    alpha: float,
    rank: int,
) -> tuple[np.ndarray, tuple]:
    """A frozen linear layer with a side path through rank numbers.

    x: (N, in). base_weight: (out, in). base_bias: (out,). lora_A: (rank, in).
    lora_B: (out, rank).
    Returns the output (N, out) and what lora_backward needs.
    """
    z = x @ lora_A.T
    output = linear_forward(x, base_weight, base_bias) + alpha / rank * (z @ lora_B.T)
    return output, (x, z)


def lora_backward(
    grad_output: np.ndarray, cache: tuple, lora_B: np.ndarray, alpha: float, rank: int
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients of lora_A and lora_B, from the gradient at the output, (N, out)."""
    x, z = cache
    grad_output = alpha / rank * grad_output
    return (grad_output @ lora_B).T @ x, grad_output.T @ z
