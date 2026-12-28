import numpy as np


def common_shape(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...] | None:
    """The shape that two shapes are broadcast to,
    or None if they do not go together."""
    axes = max(len(a), len(b))
    pairs = list(zip((1,) * (axes - len(a)) + a, (1,) * (axes - len(b)) + b))
    if any(m != n and 1 not in (m, n) for m, n in pairs):
        return None
    return tuple(n if m == 1 else m for m, n in pairs)


def mean_squared_error(prediction: np.ndarray, target: np.ndarray) -> float:
    """The mean squared difference of N pairs.

    Each side is (N,) or (N, 1), and anything else a ValueError.
    """
    p, t = _line(prediction), _line(target)
    if len(p) != len(t):
        raise ValueError(f"{len(p)} predictions for {len(t)} targets")
    return float(np.mean((p - t) ** 2))


def _line(x: np.ndarray) -> np.ndarray:
    if x.ndim == 2 and x.shape[1] == 1:
        return x[:, 0]
    if x.ndim != 1:
        raise ValueError(f"expected (N,) or (N, 1), and not {x.shape}")
    return x
