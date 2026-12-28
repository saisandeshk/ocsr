import numpy as np

from _load import load_solution

loss_and_gradients = load_solution("research-w2v-skipgram-prob").loss_and_gradients


def cbow_step(
    V: np.ndarray, U: np.ndarray, context: list[int], o: int
) -> tuple[float, np.ndarray, np.ndarray]:
    """The loss for guessing word o from its context,
    and the gradients for V and U, both (N, D)."""
    loss, dh, dU = loss_and_gradients(V[context].mean(axis=0), U, o)
    dV = np.zeros_like(V)
    np.add.at(dV, context, dh / len(context))
    return loss, dV, dU


def examples(ids: list[int], window: int) -> list[tuple[list[int], int]]:
    """For each place of a text the pair of its context, a list of word numbers,
    and its own word."""
    return [
        (ids[max(0, t - window) : t] + ids[t + 1 : t + 1 + window], o)
        for t, o in enumerate(ids)
    ]
