import heapq
from collections import deque

import numpy as np


def own_queues(arrive: np.ndarray, work: np.ndarray, core: np.ndarray) -> np.ndarray:
    """When each request is finished, if each core has a queue of its own.

    arrive: (N,), rising, work: (N,), core: (N,), the core that a request is sent to.
    Returns (N,).
    """
    free: dict[int, float] = {}
    done = np.empty(len(arrive))
    for i, (time, need, c) in enumerate(zip(arrive, work, core)):
        done[i] = free[c] = max(time, free.get(c, 0.0)) + need
    return done


def one_queue(
    arrive: np.ndarray, work: np.ndarray, cores: int, piece: float = np.inf
) -> np.ndarray:
    """When each request is finished, if all cores take from the same queue.

    piece: how long a request may run before it has to go to the end of the queue.
    arrive: (N,), rising, work: (N,). Returns (N,).
    """
    left = [float(w) for w in work]
    done = np.empty(len(left))
    queue: deque[int] = deque()
    running: list[tuple[float, int, int]] = []  # end, how many began before, request
    began = come = 0
    while come < len(left) or running:
        now = min(
            arrive[come] if come < len(left) else np.inf,
            running[0][0] if running else np.inf,
        )
        while come < len(left) and arrive[come] == now:
            queue.append(come)
            come += 1
        while running and running[0][0] == now:
            _, _, i = heapq.heappop(running)
            if left[i] > 0:
                queue.append(i)
            else:
                done[i] = now
        while queue and len(running) < cores:
            i = queue.popleft()
            turn = min(piece, left[i])
            left[i] -= turn
            heapq.heappush(running, (now + turn, began, i))
            began += 1
    return done
