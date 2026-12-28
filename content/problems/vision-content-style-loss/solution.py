import numpy as np


def gram_matrix(F: np.ndarray) -> np.ndarray:
    """How strongly each two of the maps F, (C, H, W), are active together, (C, C)."""
    M = F.reshape(len(F), -1)
    return M @ M.T / F.size


def content_loss(F: np.ndarray, goal: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared difference of two sets of maps, (C, H, W),
    and its gradient for F."""
    return float(np.mean((F - goal) ** 2)), 2 * (F - goal) / F.size


def style_loss(F: np.ndarray, goal: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared difference of the Gram matrices,
    and its gradient for F, (C, H, W)."""
    difference = gram_matrix(F) - gram_matrix(goal)
    grad = 4 / (difference.size * F.size) * difference @ F.reshape(len(F), -1)
    return float(np.mean(difference**2)), grad.reshape(F.shape)
