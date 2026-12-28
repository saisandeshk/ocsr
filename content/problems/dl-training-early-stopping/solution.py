import copy
from typing import Any


class EarlyStopping:
    """Says when a loss has stopped improving,
    and keeps the weights of the best epoch."""

    def __init__(self, patience: int = 5, min_delta: float = 0.0):
        """Sets best_loss, best_state, counter and should_stop as they are before
        the first epoch."""
        self.patience = patience
        self.min_delta = min_delta
        self.best_loss = float("inf")
        self.best_state = None
        self.counter = 0
        self.should_stop = False

    def step(self, val_loss: float, state: Any = None) -> bool:
        """Takes the loss and the weights of one epoch, and returns whether to stop."""
        if val_loss < self.best_loss - self.min_delta:  # false for nan
            self.best_loss = val_loss
            self.best_state = copy.deepcopy(
                state
            )  # training goes on and changes the arrays in place
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.should_stop = True
        return self.should_stop
