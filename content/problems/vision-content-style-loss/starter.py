import numpy as np


def gram_matrix(F: np.ndarray) -> np.ndarray:
    """How strongly each two of the maps F, (C, H, W), are active together, (C, C)."""
    ...


def content_loss(F: np.ndarray, goal: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared difference of two sets of maps, (C, H, W),
    and its gradient for F."""
    ...


def style_loss(F: np.ndarray, goal: np.ndarray) -> tuple[float, np.ndarray]:
    """The mean squared difference of the Gram matrices,
    and its gradient for F, (C, H, W)."""
    ...
