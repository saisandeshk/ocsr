import numpy as np


def finish_times(seconds: list[float], micro: int) -> np.ndarray:
    """When each stage is done with each micro-batch, (p, m), in seconds from the start.

    seconds: what each of the p stages needs for one micro-batch.
    micro: the number m of micro-batches.
    """
    done = np.zeros((len(seconds), micro))
    for s, t in enumerate(seconds):
        for b in range(micro):
            arrived = done[s - 1, b] if s else 0.0
            free = done[s, b - 1] if b else 0.0
            done[s, b] = max(arrived, free) + t
    return done


def bubble(seconds: list[float], micro: int) -> float:
    """The share of their time, from 0 to 1, in which the GPUs are idle."""
    available = len(seconds) * finish_times(seconds, micro)[-1, -1]
    return float(1 - micro * sum(seconds) / available)
