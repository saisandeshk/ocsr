import numpy as np

from _load import load_solution

linear_forward = load_solution("dl-training-linear-forward").linear_forward
swish_forward = load_solution("dl-activation-swish").swish_forward


def swiglu_ffn(
    x: np.ndarray,
    weight_gate: np.ndarray,
    weight_up: np.ndarray,
    weight_down: np.ndarray,
) -> np.ndarray:
    """A feed-forward layer with a gate.

    x, result: (..., d). weight_gate, weight_up: (h, d). weight_down: (d, h).
    """
    ...


def swiglu_width(d_model: int, multiple_of: int = 256) -> int:
    """The width h with as many weights as a plain layer of width 4 * d_model,
    rounded up to a multiple."""
    ...
