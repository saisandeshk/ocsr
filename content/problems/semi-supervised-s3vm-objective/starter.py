import numpy as np


def s3vm_objective(
    w: np.ndarray,
    b: float,
    X_l: np.ndarray,
    y_l: np.ndarray,
    X_u: np.ndarray,
    C: float,
    C_u: float,
) -> float:
    """The width term, the loss of the labeled points, (L, D),
    and that of the unlabeled ones, (U, D)."""
    ...


def best_line(
    lines: list[tuple[np.ndarray, float]],
    X_l: np.ndarray,
    y_l: np.ndarray,
    X_u: np.ndarray,
    C: float,
    C_u: float,
    balance: float | None = None,
) -> int:
    """The number of the best line (w, b).

    With a balance, both sides must get about the shares of the labels.
    """
    ...


# Ready to use:


def many_lines() -> list[tuple[np.ndarray, float]]:
    """Lines (w, b) in 36 directions, at 13 distances from 0 and with 3 widths
    of the street."""
    angles = np.arange(36) * np.pi / 18
    units = np.column_stack([np.cos(angles), np.sin(angles)])
    return [
        (u / half, d / half)
        for u in units
        for d in np.linspace(-6, 6, 13)
        for half in (1.0, 2.0, 4.0)
    ]
