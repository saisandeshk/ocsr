import numpy as np

from _load import load_solution

two_way_attention_block = load_solution(
    "tabular-foundation-models-two-way-attention-block"
).two_way_attention_block


def build_table(
    train_x: np.ndarray, train_y: np.ndarray, new_x: np.ndarray
) -> np.ndarray:
    """The known rows and below them the new ones,
    with a gap for the target, (n + m, F + 1, F + 3)."""
    ...


def matching_weights(
    n_features: int, sharpness: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The weights for query, key and value, each (F + 3, F + 3),
    that find near rows and take their target."""
    ...


def in_context_predict(
    train_x: np.ndarray, train_y: np.ndarray, new_x: np.ndarray, sharpness: float
) -> np.ndarray:
    """The targets of the new rows, (m,), after one pass of the whole table
    through the block."""
    ...


# Ready to use:


def collecting_weights(n_features: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Weights along the rows, each (F + 3, F + 3):
    every cell gets the sum of channels 0 to F of its row."""
    zero = np.zeros((n_features + 3, n_features + 3))
    return zero, zero, (n_features + 1) * np.diag([1.0] * (n_features + 1) + [0.0, 0.0])
