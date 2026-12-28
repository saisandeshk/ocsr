from typing import Any

import numpy as np


class Pipeline:
    """Several steps and a model at the end that behave like one model."""

    def __init__(self, steps: list[Any]):
        *self.steps, self.model = steps

    def fit(self, X: np.ndarray, y: np.ndarray) -> "Pipeline":
        """Each step learns from what the one before it has made. X: (N, D). y: (N,)."""
        for step in self.steps:
            step.fit(X, y)
            X = step.transform(X)
        self.model.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """What the model says about new rows, after all steps.

        Nothing is learned. X: (M, D).
        """
        for step in self.steps:
            X = step.transform(X)
        return self.model.predict(X)
