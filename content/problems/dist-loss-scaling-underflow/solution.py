import numpy as np


class LossScaler:
    """Finds the number by which the loss is multiplied,
    so that the gradients fit into 16 bits."""

    def __init__(self, scale: float = 65536.0, patience: int = 2000):
        self.scale = scale
        self.patience = patience
        self.good = 0

    def unscale(self, grads: np.ndarray) -> np.ndarray | None:
        """The true gradients as float32, or None if one is not finite.

        Sets the scale for the next step.
        """
        if not np.isfinite(grads).all():
            self.scale /= 2
            self.good = 0
            return None
        true = grads.astype(np.float32) / self.scale
        self.good += 1
        if self.good == self.patience:
            self.scale *= 2
            self.good = 0
        return true
