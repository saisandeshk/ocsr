import numpy as np


def momentum_update(slow: list[np.ndarray], fast: list[np.ndarray], m: float) -> list[np.ndarray]:
    """The new weights of the slow network, which go a small way towards those of the fast one."""
    ...


def enqueue(queue: np.ndarray, place: int, keys: np.ndarray) -> tuple[np.ndarray, int]:
    """The queue, (K, D), with the oldest rows replaced by the keys, (B, D), and the place for the next ones."""
    ...


def moco_loss(q: np.ndarray, k: np.ndarray, queue: np.ndarray, tau: float) -> float:
    """How well each q, (B, D), finds its own k, (B, D), among it and the queue, (K, D)."""
    ...


# Ready to use:


def unit(x: np.ndarray) -> np.ndarray:
    """The rows of x, (N, D), scaled to the length 1."""
    return x / np.linalg.norm(x, axis=1, keepdims=True)
