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
    logits = hidden_states @ output_weight.T
    loss = next_token_cross_entropy_loss(logits, token_ids)

    V, d = output_weight.shape
    inputs, answers = (
        hidden_states[..., :-1, :].reshape(-1, d),
        token_ids[..., 1:].reshape(-1),
    )
    error = softmax_last_axis(logits[..., :-1, :].reshape(-1, V))
    error[np.arange(len(answers)), answers] -= 1
    return output_weight - lr * error.T @ inputs / len(answers), loss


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
    losses = []
    for _ in range(num_steps):
        output_weight, loss = train_output_head_one_step(
            hidden_states, token_ids, output_weight, lr
        )
        losses.append(loss)
    return output_weight, losses
