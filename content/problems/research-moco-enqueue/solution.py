import numpy as np


def momentum_update(slow: list[np.ndarray], fast: list[np.ndarray], m: float) -> list[np.ndarray]:
    """The new weights of the slow network, which go a small way towards those of the fast one."""
    return [m * s + (1 - m) * f for s, f in zip(slow, fast)]


def enqueue(queue: np.ndarray, place: int, keys: np.ndarray) -> tuple[np.ndarray, int]:
    """The queue, (K, D), with the oldest rows replaced by the keys, (B, D), and the place for the next ones."""
    rows = (place + np.arange(len(keys))) % len(queue)
    queue = queue.copy()
    queue[rows] = keys
    return queue, (place + len(keys)) % len(queue)


def moco_loss(q: np.ndarray, k: np.ndarray, queue: np.ndarray, tau: float) -> float:
    """How well each q, (B, D), finds its own k, (B, D), among it and the queue, (K, D)."""
    right = (q * k).sum(axis=1, keepdims=True)
    scores = np.concatenate([right, q @ queue.T], axis=1) / tau
    return float((np.logaddexp.reduce(scores, axis=1) - scores[:, 0]).mean())


# Ready to use:


def unit(x: np.ndarray) -> np.ndarray:
    """The rows of x, (N, D), scaled to the length 1."""
    return x / np.linalg.norm(x, axis=1, keepdims=True)
