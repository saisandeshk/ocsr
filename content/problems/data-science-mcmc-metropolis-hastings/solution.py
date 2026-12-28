from collections.abc import Callable

import numpy as np


def walk(
    log_p: Callable[[float], float],
    x: float,
    steps: int,
    width: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    """The places of a random walk that is at each one as often as p says, (steps,),
    and the share of accepted steps."""
    places, accepted, here = np.empty(steps), 0, log_p(x)
    for t in range(steps):
        new = x + width * rng.normal()
        there = log_p(new)
        if np.log(rng.random()) < there - here:
            x, here = new, there
            accepted += 1
        places[t] = x
    return places, accepted / steps


def worth(samples: np.ndarray) -> float:
    """How many independent values the samples of a walk, (N,), are worth."""
    c = samples - samples.mean()
    total = 0.0
    for k in range(1, len(c)):
        rho = c[:-k] @ c[k:] / (c @ c)
        if rho < 0:
            break
        total += rho
    return float(len(c) / (1 + 2 * total))
