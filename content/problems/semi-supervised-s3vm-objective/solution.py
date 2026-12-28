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
    if not np.isin(y_l, (-1, 1)).all():
        raise ValueError("the labels have to be -1 and 1")
    labeled = np.maximum(0, 1 - y_l * (X_l @ w + b)).sum()
    unlabeled = np.maximum(0, 1 - np.abs(X_u @ w + b)).sum()
    return float(0.5 * w @ w + C * labeled + C_u * unlabeled)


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
    best, least = -1, np.inf
    for i, (w, b) in enumerate(lines):
        if balance is not None:
            share = np.sum(X_u @ w + b > 0) / max(len(X_u), 1)
            if abs(share - np.mean(y_l == 1)) > balance:
                continue
        value = s3vm_objective(w, b, X_l, y_l, X_u, C, C_u)
        if value < least - 1e-12:
            best, least = i, value
    if best < 0:
        raise ValueError("no line divides the points in this way")
    return best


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
