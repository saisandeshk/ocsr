import numpy as np


def topic_conditional(
    text_counts: np.ndarray,
    word_counts: np.ndarray,
    totals: np.ndarray,
    alpha: float,
    beta: float,
    V: int,
) -> np.ndarray:
    """The probability of each topic for one place, (K,),
    from the counts of all other places, (K,) each."""
    ...


def sweep(
    docs: np.ndarray,
    words: np.ndarray,
    topics: np.ndarray,
    K: int,
    V: int,
    alpha: float,
    beta: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The topics, (T,), after each place has drawn a new one in turn.

    docs, words, topics: (T,).
    """
    ...


def estimates(
    docs: np.ndarray,
    words: np.ndarray,
    topics: np.ndarray,
    K: int,
    V: int,
    alpha: float,
    beta: float,
) -> tuple[np.ndarray, np.ndarray]:
    """(theta, phi): the topics of each text, (D, K),
    and the words of each topic, (K, V), as shares."""
    ...
