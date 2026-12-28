import numpy as np


def hand(angles: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """Where the hand is, (2,), for an arm with these angles, (n,),
    and lengths, (n,)."""
    phi = np.cumsum(angles)
    return np.array([lengths @ np.cos(phi), lengths @ np.sin(phi)])


def jacobian(angles: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """How the hand moves, (2, n), if each of the joints turns a little."""
    phi = np.cumsum(angles)
    moves = lengths * np.stack([-np.sin(phi), np.cos(phi)])
    return np.cumsum(moves[:, ::-1], axis=1)[:, ::-1]


def reach(
    target: np.ndarray,
    angles: np.ndarray,
    lengths: np.ndarray,
    steps: int,
    damping: float,
) -> np.ndarray:
    """The angles, (n,), after so many small turns that bring the hand toward
    the target, (2,)."""
    for _ in range(steps):
        J = jacobian(angles, lengths)
        way = target - hand(angles, lengths)
        way = way * min(1, 0.5 / max(np.linalg.norm(way), 1e-12))
        angles = angles + J.T @ np.linalg.solve(J @ J.T + damping**2 * np.eye(2), way)
    return angles
