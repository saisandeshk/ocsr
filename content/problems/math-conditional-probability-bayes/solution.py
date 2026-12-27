import numpy as np


def joint_table(p_x: np.ndarray, y_given_x: np.ndarray) -> np.ndarray:
    """P(X = i, Y = j), (I, J), from P(X = i), (I,), and P(Y = j | X = i), (I, J)."""
    return p_x[:, None] * y_given_x


def marginal_x(joint: np.ndarray) -> np.ndarray:
    """The probabilities of X alone, (I,). joint: (I, J)."""
    return joint.sum(axis=1)


def marginal_y(joint: np.ndarray) -> np.ndarray:
    """The probabilities of Y alone, (J,). joint: (I, J)."""
    return joint.sum(axis=0)


def conditional_x_given_y(joint: np.ndarray, y_index: int) -> np.ndarray:
    """The probabilities of X, (I,), if one knows that Y is y_index."""
    return joint[:, y_index] / joint[:, y_index].sum()
