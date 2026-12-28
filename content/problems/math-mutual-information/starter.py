import numpy as np

from _load import load_solution

_tables = load_solution("math-conditional-probability-bayes")
marginal_x = _tables.marginal_x
marginal_y = _tables.marginal_y
kl_divergence = load_solution("math-kl-divergence").kl_divergence


def mutual_information(joint: np.ndarray, base: float = 2.0) -> float:
    """How far the joint probabilities, (I, J), are from independence,
    in bits for the base 2."""
    ...


def bits_about(x: np.ndarray, y: np.ndarray) -> float:
    """How many bits the label in one column, (N,),
    tells about the label in the other, (N,)."""
    ...
