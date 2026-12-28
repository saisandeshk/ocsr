import numpy as np


def compute_output_logits(
    hidden_states: np.ndarray,
    embedding_table: np.ndarray,
    tied: bool,
    output_weight: np.ndarray | None = None,
) -> np.ndarray:
    """A score for every word, (..., V), from vectors (..., d) and the table (V, d)
    that the model uses at its end."""
    ...


def grow_vocabulary(
    embedding_table: np.ndarray, output_weight: np.ndarray, count: int
) -> tuple[np.ndarray, np.ndarray]:
    """Both tables with count more rows, (V + count, d). One shared table stays one."""
    ...
