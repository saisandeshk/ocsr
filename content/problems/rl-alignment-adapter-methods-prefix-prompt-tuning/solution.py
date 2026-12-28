import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def prompt_tuning_augment(
    input_embeddings: np.ndarray, soft_prompt_embeddings: np.ndarray
) -> np.ndarray:
    """Learned vectors (P, d) in front of a text (T, d). Returns (P + T, d)."""
    return np.concatenate([soft_prompt_embeddings, input_embeddings])


def prefix_tuning_augment(
    key: np.ndarray,
    value: np.ndarray,
    prefix_keys: np.ndarray,
    prefix_values: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Learned keys and values, P rows each, in front of those of a text, T rows each.

    Returns key, value.
    """
    return np.concatenate([prefix_keys, key]), np.concatenate([prefix_values, value])


def extend_mask(mask: np.ndarray, prefix_len: int) -> np.ndarray:
    """A mask that is added to the scores, with open columns for the prefix in front.

    (T, T) -> (T, P + T).
    """
    return np.pad(mask, ((0, 0), (prefix_len, 0)))


def count_trainable_parameters_prompt_tuning(prompt_len: int, hidden_dim: int) -> int:
    """The numbers that prompt tuning trains."""
    return prompt_len * hidden_dim


def count_trainable_parameters_prefix_tuning(
    num_layers: int, prefix_len: int, hidden_dim: int
) -> int:
    """The numbers that prefix tuning trains: keys and values in each layer."""
    return num_layers * 2 * prefix_len * hidden_dim
