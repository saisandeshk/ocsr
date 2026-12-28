import numpy as np


def ssm_scan(a: np.ndarray, b: np.ndarray, x: np.ndarray) -> list[float]:
    """All states of h = a h + b x, from h = 0.

    a, b: a number or one for each word. x: (T,).
    """
    h, states = 0.0, []
    for a_t, b_t, x_t in zip(np.broadcast_to(a, len(x)), np.broadcast_to(b, len(x)), x):
        h = float(a_t * h + b_t * x_t)
        states.append(h)
    return states


def combine(first: tuple, second: tuple) -> tuple:
    """The step that does the first and then the second.

    A step (a, u) stands for h -> a h + u.
    """
    a1, u1 = first
    a2, u2 = second
    return a2 * a1, a2 * u1 + u2


def scan_by_doubling(a: np.ndarray, u: np.ndarray) -> np.ndarray:
    """All states of h = a h + u, from h = 0, with one combination of all positions
    in each round. All (T, ...)."""
    a, u = np.array(a), np.array(u)
    distance = 1
    while distance < len(u):
        a[distance:], u[distance:] = combine(
            (a[:-distance], u[:-distance]), (a[distance:], u[distance:])
        )
        distance *= 2
    return u
