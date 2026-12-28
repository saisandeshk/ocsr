import numpy as np

Weights = dict[str, np.ndarray]


def share_out(weights: Weights, P: int) -> list[Weights]:
    """For each card, the columns of W_Q, W_K and W_V and the rows of W_O
    that belong to its heads."""
    pieces = {
        name: np.split(W, P, axis=0 if name == "W_O" else 1)
        for name, W in weights.items()
    }
    return [{name: pieces[name][rank] for name in weights} for rank in range(P)]


def on_one_card(x: np.ndarray, part: Weights, w: int) -> np.ndarray:
    """What a card adds to the result, (T, d):
    causal attention with its heads of the width w, times its W_O."""
    T = len(x)
    q, k, v = (
        (x @ part[name]).reshape(T, -1, w).swapaxes(0, 1)
        for name in ("W_Q", "W_K", "W_V")
    )
    scores = q @ k.swapaxes(1, 2) / np.sqrt(w)
    scores[:, np.triu(np.ones((T, T), dtype=bool), k=1)] = -np.inf
    mix = np.exp(scores - scores.max(axis=-1, keepdims=True))
    mix /= mix.sum(axis=-1, keepdims=True)
    return (mix @ v).swapaxes(0, 1).reshape(T, -1) @ part["W_O"]


def parallel_attention(x: np.ndarray, weights: Weights, w: int, P: int) -> np.ndarray:
    """Causal attention with many heads for a text (T, d), computed on P cards."""
    return sum(on_one_card(x, part, w) for part in share_out(weights, P))


def numbers_sent(T: int, d: int, H: int, w: int, early: bool) -> int:
    """How many numbers have to be exchanged: before W_O if early,
    otherwise after it."""
    return T * (H * w if early else d)
