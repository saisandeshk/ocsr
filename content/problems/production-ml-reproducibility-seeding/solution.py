import json

import numpy as np


class Run:
    """A linear model that learns by gradient descent with momentum.

    X: (N, D). y: (N,).
    """

    def __init__(self, X: np.ndarray, y: np.ndarray, seed: int):
        self.X, self.y = X, y
        self.rng = np.random.default_rng(seed)
        self.w = self.rng.normal(size=X.shape[1])
        self.velocity = np.zeros(X.shape[1])
        self.steps = 0

    def step(self) -> None:
        rows = self.rng.integers(len(self.y), size=8)
        error = self.X[rows] @ self.w - self.y[rows]
        gradient = 2 * self.X[rows].T @ error / 8
        self.velocity = 0.9 * self.velocity + gradient
        self.w = self.w - 0.02 / (1 + self.steps / 100) * self.velocity
        self.steps += 1


def save(run: Run) -> str:
    """Everything that the run needs to go on, as JSON."""
    return json.dumps(
        {
            "w": run.w.tolist(),
            "velocity": run.velocity.tolist(),
            "steps": run.steps,
            "rng": run.rng.bit_generator.state,
        }
    )


def load(text: str, X: np.ndarray, y: np.ndarray) -> Run:
    """A run on the same data that goes on where the saved one was."""
    saved = json.loads(text)
    run = Run(X, y, seed=0)
    run.w = np.array(saved["w"])
    run.velocity = np.array(saved["velocity"])
    run.steps = saved["steps"]
    run.rng.bit_generator.state = saved["rng"]
    return run
