from collections.abc import Callable

import numpy as np

from _load import load_solution

LogDensity = Callable[[np.ndarray], float]
Gradient = Callable[[np.ndarray], np.ndarray]


def energy(log_p: LogDensity, x: np.ndarray, p: np.ndarray) -> float:
    """x, p: shape (d,). returns: the energy of a ball at x with momentum p"""
    ...


def leapfrog(
    grad: Gradient, x: np.ndarray, p: np.ndarray, step: float, count: int
) -> tuple[np.ndarray, np.ndarray]:
    """returns: place and momentum after count steps, both (d,)"""
    ...


def sample(
    log_p: LogDensity,
    grad: Gradient,
    x: np.ndarray,
    step: float,
    count: int,
    n: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    """
    x: shape (d,), where to begin
    returns: n places, (n, d), and the share of the proposals that were accepted
    """
    ...


# Ready to use:


def worth(samples: np.ndarray) -> float:
    """samples: shape (n,). returns: how many independent ones they are worth"""
    return load_solution("data-science-mcmc-metropolis-hastings").worth(samples)
