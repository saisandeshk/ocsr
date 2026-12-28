import numpy as np


def output_projection_tied(
    hidden_states: np.ndarray, embedding_table: np.ndarray
) -> np.ndarray:
    """Scores for all words with the table of the start.

    hidden_states: (..., d). table: (V, d). Result: (..., V).
    """
    ...


def output_projection_untied(
    hidden_states: np.ndarray, output_weight: np.ndarray
) -> np.ndarray:
    """Scores for all words with a table of its own.

    hidden_states: (..., d). table: (V, d). Result: (..., V).
    """
    ...


def tied_embedding_gradient(
    token_ids: np.ndarray,
    grad_embedded: np.ndarray,
    hidden_states: np.ndarray,
    grad_logits: np.ndarray,
) -> np.ndarray:
    """The gradient of a table that is used at both ends, (V, d).

    token_ids: (...). grad_embedded: (..., d). hidden_states: (..., d).
    grad_logits: (..., V).
    """
    ...
