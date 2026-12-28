import numpy as np

from _load import load_solution

next_token_cross_entropy_loss = load_solution(
    "txf-lm-next-token-cross-entropy"
).next_token_cross_entropy_loss
softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def train_output_head_one_step(
    hidden_states: np.ndarray,
    token_ids: np.ndarray,
    output_weight: np.ndarray,
    lr: float,
) -> tuple[np.ndarray, float]:
    """One step.

    hidden_states: (..., T, d). token_ids: (..., T).
    Returns the new table (V, d) and the old loss.
    """
    ...


def train_output_head(
    hidden_states: np.ndarray,
    token_ids: np.ndarray,
    output_weight: np.ndarray,
    lr: float,
    num_steps: int,
) -> tuple[np.ndarray, list[float]]:
    """Several steps on the same texts.

    Returns the last table and the loss before each step.
    """
    ...
