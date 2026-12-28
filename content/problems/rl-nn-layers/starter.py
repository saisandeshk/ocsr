import numpy as np


def forward(net: list[np.ndarray], x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The hidden layer (B, H) and the output (B, O) for x, (B, D).

    net: W1 (D, H), b1 (H,), W2 (H, O), b2 (O,).
    """
    ...


def backward(
    net: list[np.ndarray], x: np.ndarray, h: np.ndarray, g: np.ndarray
) -> list[np.ndarray]:
    """The gradients of W1, b1, W2, b2, from the gradient g of the output, (B, O)."""
    ...


def td_step(
    net: list[np.ndarray],
    x: np.ndarray,
    r: np.ndarray,
    x_next: np.ndarray,
    done: np.ndarray,
    gamma: float,
    lr: float,
    through: bool,
) -> float:
    """One step on the squared surprise, in place.

    x, x_next: (B, D), r, done: (B,). Returns the loss from before.
    """
    ...


# Ready to use:


def init(D: int, H: int, O: int, rng: np.random.Generator) -> list[np.ndarray]:
    """A new network with D inputs, H hidden units and O outputs."""
    return [
        rng.normal(size=(D, H)) * np.sqrt(2 / D),
        np.zeros(H),
        rng.normal(size=(H, O)) * 0.1,
        np.zeros(O),
    ]
