import numpy as np

from _load import load_solution

zoh_discretize = load_solution("research-mamba-zoh-discretize").zoh_discretize
scan_by_doubling = load_solution("research-mamba-ssm-scan").scan_by_doubling


def selective_step(delta_raw: np.ndarray) -> np.ndarray:
    """The softplus: any number becomes a positive step size. Same shape."""
    ...


def selective_scan(
    x: np.ndarray, delta_raw: np.ndarray, A: np.ndarray, B: np.ndarray, C: np.ndarray
) -> np.ndarray:
    """One channel of a selective state space.

    x, delta_raw, result: (T,). A: (N,), negative. B, C: (T, N).
    """
    ...
