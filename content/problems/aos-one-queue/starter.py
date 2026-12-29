import numpy as np


def own_queues(arrive: np.ndarray, work: np.ndarray, core: np.ndarray) -> np.ndarray:
    """When each request is finished, if each core has a queue of its own.

    arrive: (N,), rising, work: (N,), core: (N,), the core that a request is sent to.
    Returns (N,).
    """
    ...


def one_queue(
    arrive: np.ndarray, work: np.ndarray, cores: int, piece: float = np.inf
) -> np.ndarray:
    """When each request is finished, if all cores take from the same queue.

    piece: how long a request may run before it has to go to the end of the queue.
    arrive: (N,), rising, work: (N,). Returns (N,).
    """
    ...
