import numpy as np

from _load import load_solution

loss_and_gradients = load_solution("research-w2v-skipgram-prob").loss_and_gradients


def cbow_step(
    V: np.ndarray, U: np.ndarray, context: list[int], o: int
) -> tuple[float, np.ndarray, np.ndarray]:
    """The loss for guessing word o from its context,
    and the gradients for V and U, both (N, D)."""
    ...


def examples(ids: list[int], window: int) -> list[tuple[list[int], int]]:
    """For each place of a text the pair of its context, a list of word numbers,
    and its own word."""
    ...
