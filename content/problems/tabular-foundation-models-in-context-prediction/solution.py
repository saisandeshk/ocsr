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
    n, F = train_x.shape
    x, f = np.vstack([train_x, new_x]), np.arange(F)
    table = np.zeros((len(x), F + 1, F + 3))
    table[:, f, f] = x
    table[:, :F, F] = x**2
    table[:n, F, F + 1] = train_y
    table[n:, F, F + 2] = 1
    return table


def matching_weights(
    n_features: int, sharpness: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The weights for query, key and value, each (F + 3, F + 3),
    that find near rows and take their target."""
    F, d = n_features, n_features + 3
    f = np.arange(F)
    w_query, w_key, w_value = np.zeros((3, d, d))
    w_query[f, f] = w_query[F + 2, F] = sharpness * np.sqrt(d)
    w_key[f, f], w_key[F, F], w_key[F + 2, F] = 1, -0.5, -1000
    w_value[F + 1, F + 1] = 1
    return w_query, w_key, w_value


def in_context_predict(
    train_x: np.ndarray, train_y: np.ndarray, new_x: np.ndarray, sharpness: float
) -> np.ndarray:
    """The targets of the new rows, (m,), after one pass of the whole table
    through the block."""
    n, F = train_x.shape
    table = build_table(train_x, train_y, new_x)
    out = two_way_attention_block(
        table, collecting_weights(F), matching_weights(F, sharpness)
    )
    return out[n:, F, F + 1]


# Ready to use:


def collecting_weights(n_features: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Weights along the rows, each (F + 3, F + 3):
    every cell gets the sum of channels 0 to F of its row."""
    zero = np.zeros((n_features + 3, n_features + 3))
    return zero, zero, (n_features + 1) * np.diag([1.0] * (n_features + 1) + [0.0, 0.0])
