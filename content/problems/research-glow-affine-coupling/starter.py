import numpy as np


def forward(x: np.ndarray, step: dict) -> tuple[np.ndarray, np.ndarray]:
    """One step of the flow for points x, (N, D): the result, (N, D),
    and the logarithm of the stretching, (N,)."""
    ...


def inverse(y: np.ndarray, step: dict) -> np.ndarray:
    """The points x, (N, D), that the step has turned into y, (N, D)."""
    ...


def log_density(x: np.ndarray, steps: list[dict]) -> np.ndarray:
    """ln p(x) for each point of x, (N, D), if the steps turn data into plain noise.

    Returns (N,).
    """
    ...


# Ready to use:


def random_step(D: int, seed: int) -> dict:
    """A step for points with D values, with random weights and a small
    network of one layer."""
    rng = np.random.default_rng(seed)
    in_s, in_t = rng.normal(size=(2, D // 2, D // 2))
    return {
        "scale": rng.choice([-1, 1], size=D) * rng.uniform(0.8, 1.5, size=D),
        "bias": rng.normal(size=D) / 2,
        "W": np.linalg.qr(rng.normal(size=(D, D)))[0] + 0.1 * rng.normal(size=(D, D)),
        "net": lambda a: (np.tanh(a @ in_s) / 2, 2 * np.sin(2 * a @ in_t)),
    }
