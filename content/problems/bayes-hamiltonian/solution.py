from collections.abc import Callable

import numpy as np

from _load import load_solution

LogDensity = Callable[[np.ndarray], float]
Gradient = Callable[[np.ndarray], np.ndarray]


def energy(log_p: LogDensity, x: np.ndarray, p: np.ndarray) -> float:
    return float(p @ p / 2 - log_p(x))


def leapfrog(
    grad: Gradient, x: np.ndarray, p: np.ndarray, step: float, count: int
) -> tuple[np.ndarray, np.ndarray]:
    p = p + step / 2 * grad(x)
    for _ in range(count - 1):
        x = x + step * p
        p = p + step * grad(x)
    x = x + step * p
    return x, p + step / 2 * grad(x)


def sample(
    log_p: LogDensity,
    grad: Gradient,
    x: np.ndarray,
    step: float,
    count: int,
    n: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    places = np.empty((n, len(x)))
    accepted = 0
    for i in range(n):
        p = rng.normal(size=len(x))
        new, momentum = leapfrog(grad, x, p, step, count)
        lost = energy(log_p, x, p) - energy(log_p, new, momentum)
        if np.log(rng.random()) < lost:
            x = new
            accepted += 1
        places[i] = x
    return places, accepted / n


def worth(samples: np.ndarray) -> float:
    return load_solution("data-science-mcmc-metropolis-hastings").worth(samples)
