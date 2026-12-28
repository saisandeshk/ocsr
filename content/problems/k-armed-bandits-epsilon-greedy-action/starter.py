import numpy as np


def epsilon_greedy_probabilities(q_values: np.ndarray, epsilon: float) -> np.ndarray:
    """The probability of each arm, shape (K,),
    from the mean reward of each arm so far, shape (K,)."""
    ...


def epsilon_greedy_action(
    q_values: np.ndarray, epsilon: float, rng: np.random.Generator
) -> tuple[int, float]:
    """An arm that is drawn with these probabilities,
    and the probability that it had."""
    ...
