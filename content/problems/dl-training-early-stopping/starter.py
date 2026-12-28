from typing import Any


class EarlyStopping:
    """Says when a loss has stopped improving,
    and keeps the weights of the best epoch."""

    def __init__(self, patience: int = 5, min_delta: float = 0.0):
        """Sets best_loss, best_state, counter and should_stop as they are before
        the first epoch."""
        ...

    def step(self, val_loss: float, state: Any = None) -> bool:
        """Takes the loss and the weights of one epoch, and returns whether to stop."""
        ...
