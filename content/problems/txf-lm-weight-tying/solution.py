import numpy as np


def compute_output_logits(
    hidden_states: np.ndarray,
    embedding_table: np.ndarray,
    tied: bool,
    output_weight: np.ndarray | None = None,
) -> np.ndarray:
    """A score for every word, (..., V), from vectors (..., d) and the table (V, d)
    that the model uses at its end."""
    table = embedding_table if tied else output_weight
    return hidden_states @ table.T


def grow_vocabulary(
    embedding_table: np.ndarray, output_weight: np.ndarray, count: int
) -> tuple[np.ndarray, np.ndarray]:
    """Both tables with count more rows, (V + count, d). One shared table stays one."""

    def grow(table):
        return np.vstack([table, np.tile(table.mean(axis=0), (count, 1))])

    new_table = grow(embedding_table)
    return new_table, new_table if output_weight is embedding_table else grow(
        output_weight
    )
