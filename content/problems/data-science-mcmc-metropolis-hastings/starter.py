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
    ...


def worth(samples: np.ndarray) -> float:
    """How many independent values the samples of a walk, (N,), are worth."""
    ...
