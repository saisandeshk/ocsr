import numpy as np

Weights = dict[str, np.ndarray]


def share_out(weights: Weights, P: int) -> list[Weights]:
    """For each card, the columns of W_Q, W_K and W_V and the rows of W_O
    that belong to its heads."""
    ...


def on_one_card(x: np.ndarray, part: Weights, w: int) -> np.ndarray:
    """What a card adds to the result, (T, d):
    causal attention with its heads of the width w, times its W_O."""
    ...


def parallel_attention(x: np.ndarray, weights: Weights, w: int, P: int) -> np.ndarray:
    """Causal attention with many heads for a text (T, d), computed on P cards."""
    ...


def numbers_sent(T: int, d: int, H: int, w: int, early: bool) -> int:
    """How many numbers have to be exchanged: before W_O if early,
    otherwise after it."""
    ...
